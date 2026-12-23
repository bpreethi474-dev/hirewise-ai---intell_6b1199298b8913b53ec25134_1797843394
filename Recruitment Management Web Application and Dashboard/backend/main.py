"""Main FastAPI application for HireWise AI — Milestone 4 (M3).

Run locally from the repository root:
    uvicorn backend.main:app --app-dir "Recruitment Management Web Application and Dashboard" --reload --port 8000
"""

from __future__ import annotations

import logging
from typing import Callable

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import BackendConfig, ensure_module_paths
from .database import HireWiseDatabase
from .routes import candidates, jobs, resumes
from .schemas import ErrorDetail, ErrorResponse, HealthResponse

ensure_module_paths()

from ai_screening.config import ScreeningConfig  # noqa: E402
from ai_screening.screening_agent import CandidateScreeningAgent  # noqa: E402

logger = logging.getLogger("hirewise.api")


def create_app(
    config: BackendConfig | None = None,
    *,
    db: HireWiseDatabase | None = None,
    screening_agent_factory: Callable[[], CandidateScreeningAgent] | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    active_config = config or BackendConfig.from_env()
    active_db = db or HireWiseDatabase(active_config.database_path)
    active_agent_factory = screening_agent_factory or (lambda: CandidateScreeningAgent())

    app = FastAPI(
        title=active_config.app_name,
        version=active_config.app_version,
        description=(
            "REST API backend for HireWise AI — Intelligent Candidate Screening and "
            "Recruitment Automation System. Integrates M5's PDF/DOCX resume processing "
            "module and M2's LangChain/LangGraph/Gemini screening engine."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    app.state.config = active_config
    app.state.db = active_db
    app.state.screening_agent_factory = active_agent_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_config.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Consistent error shapes matching API_CONTRACTS.md
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            f"{'.'.join(str(loc) for loc in err.get('loc', []))}: {err.get('msg', '')}"
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=ErrorResponse(
                error=ErrorDetail(
                    code="VALIDATION_ERROR",
                    message="Request validation failed. Please check the provided fields.",
                    details=details,
                )
            ).model_dump(),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        _request: Request, exc: HTTPException
    ) -> JSONResponse:
        code = "NOT_FOUND" if exc.status_code == 404 else f"HTTP_{exc.status_code}"
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                error=ErrorDetail(code=code, message=str(exc.detail))
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        _request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("Unhandled API error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=ErrorResponse(
                error=ErrorDetail(
                    code="INTERNAL_ERROR",
                    message="An unexpected server error occurred.",
                )
            ).model_dump(),
        )

    @app.get(
        "/",
        tags=["system"],
        summary="API root overview",
    )
    def root() -> dict[str, str]:
        return {
            "service": active_config.app_name,
            "version": active_config.app_version,
            "docs": "/docs",
            "health": "/health",
        }

    @app.get(
        "/health",
        response_model=HealthResponse,
        tags=["system"],
        summary="Check API, database, and AI screening service status",
    )
    def health_check() -> HealthResponse:
        screening_cfg = ScreeningConfig.from_env()
        db_ok = active_db.ping()
        return HealthResponse(
            status="ok",
            service=active_config.app_name,
            version=active_config.app_version,
            database_status="ok" if db_ok else "error",
            ai_mode=screening_cfg.effective_mode,
            gemini_configured=screening_cfg.has_valid_api_key,
            gemini_model=screening_cfg.gemini_model,
            max_upload_size_mb=active_config.max_upload_size_mb,
            max_upload_files=active_config.max_upload_files,
            allowed_extensions=list(active_config.allowed_extensions),
            counts=active_db.get_counts() if db_ok else {},
        )

    app.include_router(resumes.router)
    app.include_router(candidates.router)
    app.include_router(jobs.router)

    return app


app = create_app()
