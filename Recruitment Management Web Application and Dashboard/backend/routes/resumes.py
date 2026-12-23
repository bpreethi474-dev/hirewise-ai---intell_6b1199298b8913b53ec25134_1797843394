"""Resume upload route integrating M5's `resume_processing` module with SQLite persistence."""

from __future__ import annotations

from fastapi import APIRouter, File, Request, Response, UploadFile, status
from fastapi.responses import JSONResponse

from ..config import ensure_module_paths
from ..database import HireWiseDatabase
from ..schemas import ErrorDetail, ErrorResponse, ResumeUploadItemResult, UploadBatchResponse

ensure_module_paths()

from resume_processing.config import load_config as load_resume_config  # noqa: E402
from resume_processing.pipeline import process_resume_bytes  # noqa: E402
from resume_processing.upload_handler import sanitize_display_filename  # noqa: E402

CHUNK_SIZE = 64 * 1024  # 64 KiB


async def _read_upload_bounded(upload: UploadFile, max_bytes: int) -> tuple[bytes, bool]:
    """Read upload incrementally, aborting once size exceeds `max_bytes`."""
    chunks: list[bytes] = []
    total = 0
    limit = max_bytes + 1
    while total < limit:
        chunk = await upload.read(min(CHUNK_SIZE, limit - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks), total > max_bytes


router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post(
    "/upload",
    response_model=UploadBatchResponse,
    responses={
        400: {"model": ErrorResponse, "description": "No files or too many files"},
        207: {"model": UploadBatchResponse, "description": "Mixed batch results"},
        422: {"model": UploadBatchResponse, "description": "All uploaded files failed"},
    },
    summary="Upload and parse one or more PDF/DOCX resumes",
)
async def upload_resumes(
    request: Request,
    response: Response,
    files: list[UploadFile] = File(...),
) -> UploadBatchResponse | JSONResponse:
    """Delegate parsing/validation to M5's pipeline and persist extracted profiles."""
    db: HireWiseDatabase = request.app.state.db
    resume_config = load_resume_config()

    if not files:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=ErrorResponse(
                error=ErrorDetail(
                    code="VALIDATION_ERROR",
                    message="At least one PDF or DOCX resume file must be uploaded.",
                )
            ).model_dump(),
        )

    if len(files) > resume_config.max_upload_files:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=ErrorResponse(
                error=ErrorDetail(
                    code="TOO_MANY_FILES",
                    message=(
                        f"Too many files uploaded. Maximum per request: "
                        f"{resume_config.max_upload_files}."
                    ),
                    details=[f"Received {len(files)} files."],
                )
            ).model_dump(),
        )

    seen_hashes = db.get_existing_content_hashes()
    results: list[ResumeUploadItemResult] = []

    for upload in files:
        try:
            content, exceeded = await _read_upload_bounded(
                upload, resume_config.max_upload_size_bytes
            )
        finally:
            await upload.close()

        if exceeded:
            results.append(
                ResumeUploadItemResult(
                    filename=sanitize_display_filename(upload.filename),
                    status="error",
                    size_bytes=len(content),
                    error=ErrorDetail(
                        code="FILE_TOO_LARGE",
                        message=(
                            f"File exceeds the maximum allowed size of "
                            f"{resume_config.max_upload_size_mb:g} MB."
                        ),
                    ),
                )
            )
            continue

        item = process_resume_bytes(
            filename=upload.filename,
            content=content,
            content_type=upload.content_type,
            config=resume_config,
            seen_hashes=seen_hashes,
        )

        # Persist successfully or partially extracted candidate profiles
        if item.profile is not None and item.status in {"success", "partial"}:
            db.save_candidate_from_upload(
                item.profile.model_dump(),
                original_filename=item.filename,
                storage_reference=item.storage_reference,
                file_type=item.file_type,
                size_bytes=item.size_bytes,
                content_hash=item.content_hash,
            )

        results.append(item)

    succeeded = sum(1 for item in results if item.status == "success")
    partial = sum(1 for item in results if item.status == "partial")
    failed = sum(1 for item in results if item.status == "error")

    payload = UploadBatchResponse(
        total_files=len(results),
        succeeded=succeeded,
        partial=partial,
        failed=failed,
        results=results,
    )

    if failed == len(results):
        response.status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    elif failed > 0:
        response.status_code = status.HTTP_207_MULTI_STATUS
    else:
        response.status_code = status.HTTP_200_OK

    return payload
