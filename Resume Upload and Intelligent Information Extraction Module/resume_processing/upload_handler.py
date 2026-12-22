"""Safe resume upload validation and private storage handling (Subtask 2.1.1)."""

from __future__ import annotations

import hashlib
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from .config import ResumeProcessingConfig
from .schemas import SupportedFileType

PDF_MAGIC = b"%PDF-"
ZIP_MAGIC_PREFIXES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")

ALLOWED_MIME_BY_EXTENSION: dict[str, frozenset[str]] = {
    ".pdf": frozenset(
        {
            "application/pdf",
            "application/x-pdf",
            "application/octet-stream",
        }
    ),
    ".docx": frozenset(
        {
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/octet-stream",
            "application/zip",
        }
    ),
}

_UNSAFE_FILENAME_CHARS = re.compile(r'[^A-Za-z0-9._ -]+')
_WINDOWS_RESERVED_STEMS = frozenset(
    {
        "CON",
        "PRN",
        "AUX",
        "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10)),
    }
)


class UploadValidationError(Exception):
    """Structured error raised when an uploaded file fails safety checks."""

    def __init__(self, code: str, message: str, details: list[str] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or []


@dataclass(frozen=True)
class ValidatedUpload:
    """Metadata produced after validating an uploaded resume."""

    original_filename: str
    sanitized_filename: str
    extension: str
    file_type: SupportedFileType
    content_type: str | None
    size_bytes: int
    content_hash: str


def sanitize_display_filename(raw_filename: str | None) -> str:
    """Return a safe display filename stripped of paths and control characters."""
    if not raw_filename:
        return "resume"
    # Strip null bytes and normalize both POSIX and Windows separators.
    cleaned = raw_filename.replace("\x00", "").replace("\\", "/")
    basename = cleaned.rsplit("/", 1)[-1].strip()
    if not basename or basename in {".", ".."}:
        return "resume"

    path_obj = Path(basename)
    stem = _UNSAFE_FILENAME_CHARS.sub("_", path_obj.stem).strip(" ._-")
    ext = _UNSAFE_FILENAME_CHARS.sub("", path_obj.suffix).lower()

    if not stem or stem.upper() in _WINDOWS_RESERVED_STEMS:
        stem = "resume"
    # Limit stem length to prevent filesystem issues.
    stem = stem[:100]
    ext = ext[:12]
    return f"{stem}{ext}" if ext else stem


def _detect_extension(raw_filename: str | None) -> str:
    if not raw_filename:
        return ""
    cleaned = raw_filename.replace("\x00", "").replace("\\", "/").rsplit("/", 1)[-1]
    return Path(cleaned).suffix.lower()


def _verify_pdf_signature(content: bytes) -> None:
    # PDF spec permits %PDF- within the first 1024 bytes.
    if PDF_MAGIC not in content[:1024]:
        raise UploadValidationError(
            code="INVALID_FILE_CONTENT",
            message="The uploaded file does not contain a valid PDF header.",
            details=["Expected a PDF document signature (%PDF-)."],
        )


def _verify_docx_signature(content: bytes, max_uncompressed_bytes: int) -> None:
    if not content.startswith(ZIP_MAGIC_PREFIXES):
        raise UploadValidationError(
            code="INVALID_FILE_CONTENT",
            message="The uploaded file does not contain a valid DOCX archive signature.",
            details=["Expected an OOXML ZIP container (.docx)."],
        )
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise UploadValidationError(
                    code="INVALID_FILE_CONTENT",
                    message="The uploaded archive is not a valid Word (.docx) document.",
                    details=["Missing required OOXML parts (word/document.xml)."],
                )
            total_uncompressed = sum(info.file_size for info in archive.infolist())
            if total_uncompressed > max_uncompressed_bytes:
                raise UploadValidationError(
                    code="FILE_TOO_LARGE",
                    message="The DOCX document expands beyond the permitted safety limit.",
                    details=[
                        f"Uncompressed size exceeds {max_uncompressed_bytes // (1024 * 1024)} MB."
                    ],
                )
    except UploadValidationError:
        raise
    except (zipfile.BadZipFile, OSError, ValueError) as exc:
        raise UploadValidationError(
            code="CORRUPT_FILE",
            message="The uploaded DOCX file appears to be corrupted or malformed.",
            details=[type(exc).__name__],
        ) from exc


def validate_upload(
    *,
    filename: str | None,
    content: bytes,
    content_type: str | None,
    config: ResumeProcessingConfig,
) -> ValidatedUpload:
    """Validate extension, MIME type, size, empty payload, and file signature."""
    sanitized_name = sanitize_display_filename(filename)
    extension = _detect_extension(filename)

    if extension not in config.allowed_extensions:
        allowed_list = ", ".join(config.allowed_extensions)
        raise UploadValidationError(
            code="UNSUPPORTED_FILE_TYPE",
            message=f"Unsupported file format '{extension or 'unknown'}'. Allowed formats: {allowed_list}.",
            details=[f"Received filename: {sanitized_name}"],
        )

    size_bytes = len(content)
    if size_bytes == 0:
        raise UploadValidationError(
            code="EMPTY_FILE",
            message="The uploaded file is empty.",
            details=[f"File '{sanitized_name}' contains 0 bytes."],
        )

    if size_bytes > config.max_upload_size_bytes:
        raise UploadValidationError(
            code="FILE_TOO_LARGE",
            message=(
                f"File exceeds the maximum allowed size of "
                f"{config.max_upload_size_mb:g} MB."
            ),
            details=[f"Received {size_bytes} bytes."],
        )

    normalized_mime = content_type.split(";", 1)[0].strip().lower() if content_type else None
    allowed_mimes = ALLOWED_MIME_BY_EXTENSION.get(extension, frozenset())
    if normalized_mime and normalized_mime not in allowed_mimes:
        raise UploadValidationError(
            code="MIME_TYPE_MISMATCH",
            message=(
                f"MIME type '{normalized_mime}' does not match file extension '{extension}'."
            ),
            details=[f"Expected one of: {', '.join(sorted(allowed_mimes))}."],
        )

    if extension == ".pdf":
        _verify_pdf_signature(content)
        file_type: SupportedFileType = "pdf"
    elif extension == ".docx":
        _verify_docx_signature(content, config.max_docx_uncompressed_bytes)
        file_type = "docx"
    else:
        raise UploadValidationError(
            code="UNSUPPORTED_FILE_TYPE",
            message=f"Unsupported file format '{extension}'.",
        )

    content_hash = hashlib.sha256(content).hexdigest()
    return ValidatedUpload(
        original_filename=sanitized_name,
        sanitized_filename=sanitized_name,
        extension=extension,
        file_type=file_type,
        content_type=normalized_mime,
        size_bytes=size_bytes,
        content_hash=content_hash,
    )


def store_validated_upload(
    content: bytes,
    validated: ValidatedUpload,
    config: ResumeProcessingConfig,
) -> str:
    """Persist a validated upload under an opaque UUID filename inside storage_dir.

    Returns the opaque storage reference (`<uuid><ext>`), never an absolute path.
    """
    storage_root = config.upload_storage_dir.resolve()
    storage_root.mkdir(parents=True, exist_ok=True)

    storage_reference = f"{uuid4().hex}{validated.extension}"
    destination = (storage_root / storage_reference).resolve()

    # Defense-in-depth path containment check.
    if storage_root not in destination.parents:
        raise UploadValidationError(
            code="UNSAFE_STORAGE_PATH",
            message="Refusing to write upload outside the configured storage directory.",
        )

    destination.write_bytes(content)
    return storage_reference


def delete_stored_upload(storage_reference: str, config: ResumeProcessingConfig) -> None:
    """Safely remove a stored upload if processing fails after staging."""
    if not storage_reference or "/" in storage_reference or "\\" in storage_reference:
        return
    storage_root = config.upload_storage_dir.resolve()
    target = (storage_root / storage_reference).resolve()
    if storage_root not in target.parents:
        return
    if target.is_file():
        target.unlink(missing_ok=True)
