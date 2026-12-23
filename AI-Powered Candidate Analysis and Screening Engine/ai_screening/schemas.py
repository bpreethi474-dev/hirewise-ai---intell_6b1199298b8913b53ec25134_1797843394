"""Typed Pydantic schemas for Milestone 3 AI screening & matching (M2).

Preserves the baseline 9-field `ScreeningResult` contract from `API_CONTRACTS.md`
and accepts M5's `CandidateProfile` dictionary/model without duplicating it.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

ModelMode = Literal["live", "mock"]
MatchStatus = Literal["met", "partial", "missing", "not_specified", "unknown"]
RecommendationLabel = Literal[
    "strong_match",
    "good_match",
    "partial_match",
    "needs_review",
    "insufficient_data",
]


class JobDescriptionInput(BaseModel):
    """Input payload describing a job opening for analysis & screening."""

    job_id: str = "job-unspecified"
    title: str | None = None
    description: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    experience_requirements: str | None = None
    min_years_experience: float | None = Field(default=None, ge=0)
    responsibilities: list[str] = Field(default_factory=list)
    selection_criteria: list[str] = Field(default_factory=list)


class JobRequirements(BaseModel):
    """Structured requirements extracted from a job description (Task 3.1.1)."""

    job_id: str
    title: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    experience_level: str | None = None
    min_years_experience: float | None = Field(default=None, ge=0)
    responsibilities: list[str] = Field(default_factory=list)
    selection_criteria: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class CandidateEvidence(BaseModel):
    """Anonymized, job-relevant candidate evidence prepared for matching & Gemini.

    Intentionally excludes `name`, `email`, and `phone` to uphold privacy and
    responsible AI fairness requirements.
    """

    candidate_id: str
    skills: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience_entries: list[str] = Field(default_factory=list)
    experience_roles: list[str] = Field(default_factory=list)
    estimated_years_experience: float | None = None
    certifications: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    extraction_status: str = "unknown"
    warnings: list[str] = Field(default_factory=list)


class ExperienceMatch(BaseModel):
    """Structured evaluation of candidate experience against job requirements."""

    status: MatchStatus
    required_min_years: float | None = None
    candidate_estimated_years: float | None = None
    relevant_highlights: list[str] = Field(default_factory=list)
    notes: str


class EducationMatch(BaseModel):
    """Structured evaluation of candidate education against job requirements."""

    status: MatchStatus
    required: list[str] = Field(default_factory=list)
    candidate_education: list[str] = Field(default_factory=list)
    notes: str


class ScoreBreakdown(BaseModel):
    """Transparent component breakdown summing to `total_score` (0–100)."""

    required_skills_score: float = Field(ge=0, le=55)
    preferred_skills_score: float = Field(ge=0, le=15)
    experience_score: float = Field(ge=0, le=20)
    education_score: float = Field(ge=0, le=10)
    total_score: float = Field(ge=0, le=100)
    weighting_note: str = (
        "Weights: required skills 55%, preferred skills 15%, "
        "relevant experience 20%, education 10%. Score is decision support only."
    )


class MatchFeatures(BaseModel):
    """Deterministic candidate-job matching output (Task 3.1.2)."""

    candidate_id: str
    job_id: str
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    matching_preferred_skills: list[str] = Field(default_factory=list)
    missing_preferred_skills: list[str] = Field(default_factory=list)
    relevant_experience: list[str] = Field(default_factory=list)
    experience_match: ExperienceMatch
    education_match: EducationMatch
    score_breakdown: ScoreBreakdown
    warnings: list[str] = Field(default_factory=list)


class LLMExplanationOutput(BaseModel):
    """Constrained schema expected from Gemini (or deterministic mock generator)."""

    summary: str = Field(min_length=1, max_length=1200)
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    recommendation: RecommendationLabel = "needs_review"
    recommendation_rationale: str = Field(min_length=1, max_length=800)


class ScreeningResult(BaseModel):
    """Final explainable screening output aligned with `API_CONTRACTS.md`.

    Core baseline fields:
      candidate_id, job_id, relevance_score, matching_skills, missing_skills,
      relevant_experience, explanation, model_mode, review_required.
    """

    candidate_id: str
    job_id: str
    relevance_score: float = Field(ge=0, le=100)
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    relevant_experience: list[str] = Field(default_factory=list)
    explanation: str
    model_mode: ModelMode
    review_required: Literal[True] = True

    # Explainable extended fields for recruiter review & comparison UI
    matching_preferred_skills: list[str] = Field(default_factory=list)
    missing_preferred_skills: list[str] = Field(default_factory=list)
    recommendation: RecommendationLabel = "needs_review"
    recommendation_rationale: str = ""
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    score_breakdown: ScoreBreakdown | None = None
    experience_match: ExperienceMatch | None = None
    education_match: EducationMatch | None = None
    warnings: list[str] = Field(default_factory=list)

    def to_contract_dict(self) -> dict[str, Any]:
        """Return the baseline 9-field dictionary from `API_CONTRACTS.md`."""
        return {
            "candidate_id": self.candidate_id,
            "job_id": self.job_id,
            "relevance_score": self.relevance_score,
            "matching_skills": list(self.matching_skills),
            "missing_skills": list(self.missing_skills),
            "relevant_experience": list(self.relevant_experience),
            "explanation": self.explanation,
            "model_mode": self.model_mode,
            "review_required": True,
        }


class ScreeningRequest(BaseModel):
    """API request payload for screening one or more candidates against a job."""

    job: JobDescriptionInput
    candidates: list[dict[str, Any]] = Field(default_factory=list)


class ScreeningSummaryResponse(BaseModel):
    """Batch screening response ordered by descending relevance score."""

    job_id: str
    total_candidates: int
    model_mode: ModelMode
    review_required: Literal[True] = True
    results: list[ScreeningResult] = Field(default_factory=list)


class CandidateComparisonRequest(BaseModel):
    """Request payload for side-by-side comparison of candidates for a job."""

    job: JobDescriptionInput
    candidates: list[dict[str, Any]] = Field(default_factory=list)


class CandidateComparisonItem(BaseModel):
    """Ranked comparison summary row for a single candidate."""

    rank: int
    candidate_id: str
    relevance_score: float
    recommendation: RecommendationLabel
    matching_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    matching_preferred_skills: list[str] = Field(default_factory=list)
    explanation: str
    model_mode: ModelMode
    review_required: Literal[True] = True


class CandidateComparisonResponse(BaseModel):
    """Side-by-side candidate comparison result."""

    job_id: str
    model_mode: ModelMode
    review_required: Literal[True] = True
    shared_matching_skills: list[str] = Field(default_factory=list)
    items: list[CandidateComparisonItem] = Field(default_factory=list)
