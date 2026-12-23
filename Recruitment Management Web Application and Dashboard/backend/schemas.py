"""Typed Pydantic request/response schemas for HireWise AI FastAPI backend (M3).

Aligns with `API_CONTRACTS.md`, M5's `CandidateProfile` / `UploadBatchResponse`,
and M2's `JobDescriptionInput` / `ScreeningResult` / `CandidateComparisonResponse`.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from .config import ensure_module_paths

ensure_module_paths()

from ai_screening.schemas import (  # noqa: E402
    CandidateComparisonItem,
    CandidateComparisonResponse,
    EducationMatch,
    ExperienceMatch,
    JobDescriptionInput,
    JobRequirements,
    ModelMode,
    RecommendationLabel,
    ScoreBreakdown,
    ScreeningResult,
    ScreeningSummaryResponse,
)
from resume_processing.schemas import (  # noqa: E402
    CandidateProfile,
    ErrorDetail,
    ErrorResponse,
    ResumeUploadItemResult,
    UploadBatchResponse,
)

__all__ = [
    "CandidateComparisonItem",
    "CandidateComparisonResponse",
    "CandidateListResponse",
    "CandidateProfile",
    "CandidateRecordResponse",
    "CompareJobRequest",
    "EducationMatch",
    "ErrorDetail",
    "ErrorResponse",
    "ExperienceMatch",
    "HealthResponse",
    "JobCreateRequest",
    "JobDescriptionInput",
    "JobListResponse",
    "JobRecordResponse",
    "JobRequirements",
    "JobUpdateRequest",
    "ModelMode",
    "RecommendationLabel",
    "ResumeUploadItemResult",
    "ScoreBreakdown",
    "ScreenJobRequest",
    "ScreeningResult",
    "ScreeningResultWithMeta",
    "ScreeningResultsListResponse",
    "ScreeningSummaryResponse",
    "UploadBatchResponse",
]


class HealthResponse(BaseModel):
    """Public service health & capability summary (never contains secrets)."""

    status: Literal["ok"] = "ok"
    service: str = "HireWise AI API"
    version: str = "1.0.0"
    database_status: Literal["ok", "error"] = "ok"
    ai_mode: ModelMode = "mock"
    gemini_configured: bool = False
    gemini_model: str = "gemini-2.0-flash"
    max_upload_size_mb: float = 10.0
    max_upload_files: int = 20
    allowed_extensions: list[str] = Field(default_factory=lambda: [".pdf", ".docx"])
    counts: dict[str, int] = Field(default_factory=dict)


class JobCreateRequest(BaseModel):
    """Create a new job description record."""

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=20000)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    experience_requirements: str | None = None
    min_years_experience: float | None = Field(default=None, ge=0)
    responsibilities: list[str] = Field(default_factory=list)
    selection_criteria: list[str] = Field(default_factory=list)


class JobUpdateRequest(BaseModel):
    """Partial update payload for an existing job description."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1, max_length=20000)
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    education_requirements: list[str] | None = None
    experience_requirements: str | None = None
    min_years_experience: float | None = Field(default=None, ge=0)
    responsibilities: list[str] | None = None
    selection_criteria: list[str] | None = None


class JobRecordResponse(BaseModel):
    """Persisted job description record with extracted requirements."""

    job_id: str
    title: str
    description: str
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    experience_requirements: str | None = None
    min_years_experience: float | None = None
    responsibilities: list[str] = Field(default_factory=list)
    selection_criteria: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    screened_count: int = 0
    created_at: str
    updated_at: str


class JobListResponse(BaseModel):
    """List wrapper for stored jobs."""

    total: int
    jobs: list[JobRecordResponse] = Field(default_factory=list)


class CandidateRecordResponse(BaseModel):
    """Persisted candidate profile with resume metadata (no raw file path)."""

    candidate_id: str
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    skills: list[str] = Field(default_factory=list)
    education: list[dict[str, Any]] = Field(default_factory=list)
    experience: list[dict[str, Any]] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    source_file_name: str
    file_type: str | None = None
    extraction_status: str = "success"
    extraction_mode: str = "deterministic"
    warnings: list[str] = Field(default_factory=list)
    created_at: str
    updated_at: str


class CandidateListResponse(BaseModel):
    """List wrapper for stored candidates."""

    total: int
    candidates: list[CandidateRecordResponse] = Field(default_factory=list)


class ScreenJobRequest(BaseModel):
    """Flexible screening request supporting stored IDs or inline candidate payloads.

    - If neither `candidate_ids` nor `candidates` is supplied, screens ALL stored
      candidates against the stored job.
    - If `candidate_ids` is supplied, screens only those stored candidates.
    - If `candidates` is supplied, screens those inline candidate profile dicts
      directly (preserving compatibility with M2's router contract).
    - `job` may optionally be provided when calling directly without a stored job.
    """

    candidate_ids: list[str] | None = None
    candidates: list[dict[str, Any]] | None = None
    job: JobDescriptionInput | None = None


class CompareJobRequest(BaseModel):
    """Request payload for comparing multiple candidates for a job."""

    candidate_ids: list[str] | None = None
    candidates: list[dict[str, Any]] | None = None
    job: JobDescriptionInput | None = None


class ScreeningResultWithMeta(ScreeningResult):
    """ScreeningResult enriched with non-sensitive display metadata for the UI."""

    candidate_name: str | None = None
    source_file_name: str | None = None
    screened_at: str | None = None


class ScreeningResultsListResponse(BaseModel):
    """Stored screening results for a job ordered by descending relevance score."""

    job_id: str
    job_title: str | None = None
    total_candidates: int
    model_mode: ModelMode = "mock"
    review_required: Literal[True] = True
    results: list[ScreeningResultWithMeta] = Field(default_factory=list)
