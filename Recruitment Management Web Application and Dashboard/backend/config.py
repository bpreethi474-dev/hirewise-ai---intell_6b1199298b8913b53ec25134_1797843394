"""Environment-backed backend configuration for HireWise AI (M3).

Also registers M2 (`ai_screening`) and M5 (`resume_processing`) module folders
on `sys.path` so the backend directly reuses their agreed interfaces without
duplicating parsing or screening logic.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
MILESTONE_DIR = BACKEND_DIR.parent
REPO_ROOT = MILESTONE_DIR.parent

M2_MODULE_DIR = REPO_ROOT / "AI-Powered Candidate Analysis and Screening Engine"
M5_MODULE_DIR = REPO_ROOT / "Resume Upload and Intelligent Information Extraction Module"


def ensure_module_paths() -> None:
    """Ensure M2 and M5 module directories are importable."""
    for mod_dir in (M2_MODULE_DIR, M5_MODULE_DIR):
        path_str = str(mod_dir)
        if mod_dir.is_dir() and path_str not in sys.path:
            sys.path.insert(0, path_str)


def _parse_cors_origins(raw: str) -> list[str]:
    origins = [item.strip() for item in raw.split(",") if item.strip()]
    return origins or ["http://localhost:5173", "http://127.0.0.1:5173"]


def _resolve_database_path(raw_url: str) -> Path:
    """Extract a filesystem path from a `sqlite:///...` DATABASE_URL."""
    prefix = "sqlite:///"
    if raw_url.startswith(prefix):
        rel_or_abs = raw_url[len(prefix):]
    else:
        rel_or_abs = raw_url
    path = Path(rel_or_abs)
    if not path.is_absolute():
        path = REPO_ROOT / path
    return path


@dataclass(frozen=True)
class BackendConfig:
    """Runtime settings loaded from environment variables and optional `.env`."""

    app_name: str = "HireWise AI API"
    app_version: str = "1.0.0"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    database_url: str = "sqlite:///./data/hirewise.db"
    database_path: Path = REPO_ROOT / "data" / "hirewise.db"
    max_upload_size_mb: float = 10.0
    max_upload_files: int = 20
    allowed_extensions: tuple[str, ...] = (".pdf", ".docx")

    @classmethod
    def from_env(cls, env_file: Path | str | None = None) -> "BackendConfig":
        if env_file is not None:
            load_dotenv(dotenv_path=env_file, override=False)
        else:
            repo_env = REPO_ROOT / ".env"
            if repo_env.exists():
                load_dotenv(dotenv_path=repo_env, override=False)

        host = os.getenv("BACKEND_HOST", "0.0.0.0").strip() or "0.0.0.0"
        try:
            port = int(os.getenv("BACKEND_PORT", "8000"))
        except ValueError:
            port = 8000

        cors_raw = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        )
        cors_origins = _parse_cors_origins(cors_raw)

        db_url = os.getenv("DATABASE_URL", "sqlite:///./data/hirewise.db").strip()
        db_path = _resolve_database_path(db_url)

        try:
            max_mb = float(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
        except ValueError:
            max_mb = 10.0
        max_mb = max(0.5, min(50.0, max_mb))

        try:
            max_files = int(os.getenv("MAX_UPLOAD_FILES", "20"))
        except ValueError:
            max_files = 20
        max_files = max(1, min(100, max_files))

        ext_raw = os.getenv("ALLOWED_UPLOAD_EXTENSIONS", ".pdf,.docx")
        allowed_exts = tuple(
            e.strip().lower() if e.strip().startswith(".") else f".{e.strip().lower()}"
            for e in ext_raw.split(",")
            if e.strip()
        ) or (".pdf", ".docx")

        return cls(
            host=host,
            port=port,
            cors_origins=cors_origins,
            database_url=db_url,
            database_path=db_path,
            max_upload_size_mb=max_mb,
            max_upload_files=max_files,
            allowed_extensions=allowed_exts,
        )
