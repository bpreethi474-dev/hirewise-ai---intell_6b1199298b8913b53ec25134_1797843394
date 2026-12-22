"""Environment-driven configuration for Milestone 2 resume processing."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_ALLOWED_EXTENSIONS = (".pdf", ".docx")
DEFAULT_MAX_UPLOAD_SIZE_MB = 10
DEFAULT_MAX_UPLOAD_FILES = 20
DEFAULT_UPLOAD_STORAGE_DIR = "./data/uploads"
DEFAULT_MAX_DOCX_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # Zip-bomb safeguard


@dataclass(frozen=True)
class ResumeProcessingConfig:
    """Validated runtime settings for upload handling and parsing."""

    max_upload_size_mb: float = DEFAULT_MAX_UPLOAD_SIZE_MB
    allowed_extensions: tuple[str, ...] = DEFAULT_ALLOWED_EXTENSIONS
    upload_storage_dir: Path = Path(DEFAULT_UPLOAD_STORAGE_DIR)
    max_upload_files: int = DEFAULT_MAX_UPLOAD_FILES
    max_docx_uncompressed_bytes: int = DEFAULT_MAX_DOCX_UNCOMPRESSED_BYTES
    persist_uploads: bool = True

    @property
    def max_upload_size_bytes(self) -> int:
        return int(self.max_upload_size_mb * 1024 * 1024)


def _parse_extensions(raw: str | None) -> tuple[str, ...]:
    if not raw:
        return DEFAULT_ALLOWED_EXTENSIONS
    cleaned: list[str] = []
    for part in raw.split(","):
        ext = part.strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = f".{ext}"
        if ext in DEFAULT_ALLOWED_EXTENSIONS and ext not in cleaned:
            cleaned.append(ext)
    return tuple(cleaned) if cleaned else DEFAULT_ALLOWED_EXTENSIONS


def _parse_positive_float(raw: str | None, default: float) -> float:
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
    except ValueError:
        return default
    return value if value > 0 else default


def _parse_positive_int(raw: str | None, default: int) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw.strip())
    except ValueError:
        return default
    return value if value > 0 else default


def load_config(
    *,
    max_upload_size_mb: float | None = None,
    allowed_extensions: tuple[str, ...] | None = None,
    upload_storage_dir: str | Path | None = None,
    max_upload_files: int | None = None,
    persist_uploads: bool = True,
) -> ResumeProcessingConfig:
    """Build configuration from environment variables with optional overrides.

    Matches variable names documented in `.env.example`:
    - `MAX_UPLOAD_SIZE_MB`
    - `ALLOWED_UPLOAD_EXTENSIONS`
    - `UPLOAD_STORAGE_DIR`
    """
    env_max_mb = _parse_positive_float(
        os.getenv("MAX_UPLOAD_SIZE_MB"), DEFAULT_MAX_UPLOAD_SIZE_MB
    )
    env_extensions = _parse_extensions(os.getenv("ALLOWED_UPLOAD_EXTENSIONS"))
    env_storage = os.getenv("UPLOAD_STORAGE_DIR", DEFAULT_UPLOAD_STORAGE_DIR).strip()
    env_max_files = _parse_positive_int(
        os.getenv("MAX_UPLOAD_FILES"), DEFAULT_MAX_UPLOAD_FILES
    )

    return ResumeProcessingConfig(
        max_upload_size_mb=(
            max_upload_size_mb if max_upload_size_mb is not None else env_max_mb
        ),
        allowed_extensions=(
            allowed_extensions if allowed_extensions is not None else env_extensions
        ),
        upload_storage_dir=Path(
            upload_storage_dir if upload_storage_dir is not None else env_storage
        ),
        max_upload_files=(
            max_upload_files if max_upload_files is not None else env_max_files
        ),
        persist_uploads=persist_uploads,
    )
