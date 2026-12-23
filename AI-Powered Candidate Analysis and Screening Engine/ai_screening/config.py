"""Environment-backed configuration for the AI screening engine.

Never hardcode API keys or expose secrets to frontend responses or logs.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv

AIMode = Literal["live", "mock"]

_DEFAULT_MODEL = "gemini-2.0-flash"
_PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "replace_me", "changeme"}


@dataclass(frozen=True)
class ScreeningConfig:
    """Runtime settings read from environment variables."""

    gemini_api_key: str | None = None
    gemini_model: str = _DEFAULT_MODEL
    requested_mode: AIMode = "mock"
    temperature: float = 0.1
    request_timeout_seconds: float = 30.0
    max_retries: int = 1

    @property
    def has_valid_api_key(self) -> bool:
        if not self.gemini_api_key:
            return False
        return self.gemini_api_key.strip().lower() not in _PLACEHOLDER_KEYS

    @property
    def effective_mode(self) -> AIMode:
        """Return 'live' only when explicitly requested AND a non-placeholder key exists."""
        if self.requested_mode == "live" and self.has_valid_api_key:
            return "live"
        return "mock"

    @classmethod
    def from_env(cls, env_file: Path | str | None = None) -> "ScreeningConfig":
        """Load configuration from environment variables (and optional .env file)."""
        if env_file is not None:
            load_dotenv(dotenv_path=env_file, override=False)
        else:
            # Load repo-root .env if present without overriding explicit env vars
            repo_env = Path(__file__).resolve().parents[2] / ".env"
            if repo_env.exists():
                load_dotenv(dotenv_path=repo_env, override=False)

        raw_key = os.getenv("GEMINI_API_KEY", "").strip()
        api_key = None if raw_key.lower() in _PLACEHOLDER_KEYS else raw_key

        model = os.getenv("GEMINI_MODEL", _DEFAULT_MODEL).strip() or _DEFAULT_MODEL
        raw_mode = os.getenv("AI_MODE", "mock").strip().lower()
        requested_mode: AIMode = "live" if raw_mode == "live" else "mock"

        try:
            temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.1"))
        except ValueError:
            temperature = 0.1
        temperature = max(0.0, min(1.0, temperature))

        try:
            timeout = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
        except ValueError:
            timeout = 30.0
        timeout = max(1.0, min(120.0, timeout))

        try:
            max_retries = int(os.getenv("GEMINI_MAX_RETRIES", "1"))
        except ValueError:
            max_retries = 1
        max_retries = max(0, min(3, max_retries))

        return cls(
            gemini_api_key=api_key,
            gemini_model=model,
            requested_mode=requested_mode,
            temperature=temperature,
            request_timeout_seconds=timeout,
            max_retries=max_retries,
        )
