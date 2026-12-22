"""End-to-end resume processing pipeline facade for M2, M3, and M1 integration."""

from __future__ import annotations

import logging
from pathlib import Path

from .config import ResumeProcessingConfig, load_config
from .document_extractor import extract_document_text
from .profile_extractor import extract_candidate_profile
from .schemas import ErrorDetail, ResumeUploadItemResult, UploadBatchResponse
from .upload_handler import (
    UploadValidationError,
    delete_stored_upload,
    sanitize_display_filename,
    store_validated_upload,
    validate_upload,
)

logger = logging.getLogger(__name__)


def process_resume_bytes(
    *,
    filename: str | None,
    content: bytes,
    content_type: str | None = None,
    config: ResumeProcessingConfig | None = None,
    seen_hashes: set[str] | None = None,
) -> ResumeUploadItemResult:
    """Validate, optionally store, extract, preprocess, and structure one resume."""
    active_config = config or load_config()
    display_name = sanitize_display_filename(filename)
    storage_ref: str | None = None

    try:
        validated = validate_upload(
            filename=filename,
            content=content,
            content_type=content_type,
            config=active_config,
        )
    except UploadValidationError as exc:
        logger.info("Upload validation failed: code=%s size=%d", exc.code, len(content))
        return ResumeUploadItemResult(
            filename=display_name,
            status="error",
            size_bytes=len(content),
            error=ErrorDetail(code=exc.code, message=exc.message, details=exc.details),
        )

    is_duplicate = False
    warnings: list[str] = []
    if seen_hashes is not None:
        if validated.content_hash in seen_hashes:
            is_duplicate = True
            warnings.append("duplicate_file_content")
        else:
            seen_hashes.add(validated.content_hash)

    if active_config.persist_uploads:
        try:
            storage_ref = store_validated_upload(content, validated, active_config)
        except UploadValidationError as exc:
            return ResumeUploadItemResult(
                filename=validated.sanitized_filename,
                status="error",
                file_type=validated.file_type,
                size_bytes=validated.size_bytes,
                content_hash=validated.content_hash,
                is_duplicate=is_duplicate,
                warnings=warnings,
                error=ErrorDetail(code=exc.code, message=exc.message, details=exc.details),
            )

    try:
        extracted = extract_document_text(content, validated.file_type)
    except UploadValidationError as exc:
        if storage_ref is not None:
            delete_stored_upload(storage_ref, active_config)
        logger.info("Text extraction failed: type=%s code=%s", validated.file_type, exc.code)
        return ResumeUploadItemResult(
            filename=validated.sanitized_filename,
            status="error",
            file_type=validated.file_type,
            size_bytes=validated.size_bytes,
            content_hash=validated.content_hash,
            is_duplicate=is_duplicate,
            warnings=warnings,
            error=ErrorDetail(code=exc.code, message=exc.message, details=exc.details),
        )

    profile = extract_candidate_profile(
        extracted.raw_text,
        source_file_name=validated.sanitized_filename,
        upstream_warnings=[*warnings, *extracted.warnings],
    )

    if profile.extraction_status == "success":
        status = "success"
    elif profile.extraction_status == "partial":
        status = "partial"
    else:
        status = "error"

    error_detail = (
        ErrorDetail(
            code="PROFILE_EXTRACTION_EMPTY",
            message="Text was extracted, but no structured candidate details were identified.",
            details=profile.warnings,
        )
        if status == "error"
        else None
    )

    return ResumeUploadItemResult(
        filename=validated.sanitized_filename,
        status=status,
        file_type=validated.file_type,
        size_bytes=validated.size_bytes,
        storage_reference=storage_ref,
        content_hash=validated.content_hash,
        is_duplicate=is_duplicate,
        profile=profile,
        warnings=profile.warnings,
        error=error_detail,
    )


def process_resume_file(
    file_path: str | Path,
    *,
    content_type: str | None = None,
    config: ResumeProcessingConfig | None = None,
) -> ResumeUploadItemResult:
    """Read a local file and run the full resume processing pipeline."""
    path = Path(file_path)
    active_config = config or load_config()
    if not path.is_file():
        return ResumeUploadItemResult(
            filename=sanitize_display_filename(path.name),
            status="error",
            error=ErrorDetail(
                code="FILE_NOT_FOUND",
                message="The specified resume file does not exist.",
            ),
        )
    content = path.read_bytes()
    return process_resume_bytes(
        filename=path.name,
        content=content,
        content_type=content_type,
        config=active_config,
    )


def process_resume_upload_batch(
    uploads: list[tuple[str | None, bytes, str | None]],
    *,
    config: ResumeProcessingConfig | None = None,
) -> UploadBatchResponse:
    """Process multiple resumes independently, reporting per-file status."""
    active_config = config or load_config()
    seen_hashes: set[str] = set()
    results: list[ResumeUploadItemResult] = []

    for filename, content, content_type in uploads:
        item = process_resume_bytes(
            filename=filename,
            content=content,
            content_type=content_type,
            config=active_config,
            seen_hashes=seen_hashes,
        )
        results.append(item)

    succeeded = sum(1 for item in results if item.status == "success")
    partial = sum(1 for item in results if item.status == "partial")
    failed = sum(1 for item in results if item.status == "error")

    return UploadBatchResponse(
        total_files=len(results),
        succeeded=succeeded,
        partial=partial,
        failed=failed,
        results=results,
    )
