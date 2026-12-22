"""Reusable FastAPI APIRouter for `POST /resumes/upload` (M5 -> M3 interface).

M3 can mount this router directly inside the main FastAPI application:
    from resume_processing.router import create_resume_router
    app.include_router(create_resume_router())

Matches `API_CONTRACTS.md` route path (`POST /resumes/upload`) and error shape.
"""

from __future__ import annotations

from fastapi import APIRouter, File, Response, UploadFile, status
from fastapi.responses import JSONResponse

from .config import ResumeProcessingConfig, load_config
from .pipeline import process_resume_bytes
from .schemas import ErrorDetail, ErrorResponse, ResumeUploadItemResult, UploadBatchResponse
from .upload_handler import sanitize_display_filename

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


def create_resume_router(
    config: ResumeProcessingConfig | None = None,
) -> APIRouter:
    """Create a FastAPI APIRouter exposing `POST /resumes/upload`."""
    router = APIRouter(prefix="/resumes", tags=["resumes"])

    @router.post(
        "/upload",
        response_model=UploadBatchResponse,
        responses={
            400: {"model": ErrorResponse, "description": "No files or too many files"},
            207: {"model": UploadBatchResponse, "description": "Mixed batch results"},
            422: {"model": UploadBatchResponse, "description": "All uploaded files failed"},
        },
        summary="Upload and process one or more PDF/DOCX resumes",
    )
    async def upload_resumes(
        response: Response,
        files: list[UploadFile] = File(...),
    ) -> UploadBatchResponse | JSONResponse:
        active_config = config or load_config()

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

        if len(files) > active_config.max_upload_files:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=ErrorResponse(
                    error=ErrorDetail(
                        code="TOO_MANY_FILES",
                        message=(
                            f"Too many files uploaded. Maximum per request: "
                            f"{active_config.max_upload_files}."
                        ),
                        details=[f"Received {len(files)} files."],
                    )
                ).model_dump(),
            )

        seen_hashes: set[str] = set()
        results: list[ResumeUploadItemResult] = []

        for upload in files:
            try:
                content, exceeded = await _read_upload_bounded(
                    upload, active_config.max_upload_size_bytes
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
                                f"{active_config.max_upload_size_mb:g} MB."
                            ),
                        ),
                    )
                )
                continue

            item = process_resume_bytes(
                filename=upload.filename,
                content=content,
                content_type=upload.content_type,
                config=active_config,
                seen_hashes=seen_hashes,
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

    return router
