"""Verify local Python packages and .env configuration for HireWise AI."""
import importlib
import os
import sys
from pathlib import Path

REQUIRED_PACKAGES = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("pydantic", "pydantic"),
    ("python-dotenv", "dotenv"),
    ("pypdf", "pypdf"),
    ("python-docx", "docx"),
    ("langchain", "langchain"),
    ("langgraph", "langgraph"),
    ("langchain-google-genai", "langchain_google_genai"),
]


def main() -> int:
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    missing = []
    for dist_name, module_name in REQUIRED_PACKAGES:
        try:
            mod = importlib.import_module(module_name)
            version = getattr(mod, "__version__", "installed")
            print(f"  [OK] {dist_name}: {version}")
        except ImportError as exc:
            print(f"  [MISSING] {dist_name}: {exc}")
            missing.append(dist_name)

    env_path = Path(__file__).parent / ".env"
    env_example_path = Path(__file__).parent / ".env.example"
    print(f".env.example exists: {env_example_path.exists()}")
    print(f".env exists: {env_path.exists()}")

    if env_path.exists():
        from dotenv import load_dotenv
        load_dotenv(env_path)
        key = os.getenv("GEMINI_API_KEY", "")
        configured = bool(key and key != "your_gemini_api_key_here")
        print(f"GEMINI_API_KEY configured (non-placeholder): {configured}")
        print(f"AI_MODE: {os.getenv('AI_MODE', 'not set')}")
    else:
        print("GEMINI_API_KEY configured: False (.env not yet created from .env.example)")

    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
