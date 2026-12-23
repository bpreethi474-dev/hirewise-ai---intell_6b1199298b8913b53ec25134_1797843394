"""Milestone 3 AI Screening Package (M2 — D Ramyashree / ramyabasappadt63)."""

from .config import ScreeningConfig
from .gemini_client import GeminiScreeningClient, GeminiScreeningError
from .job_processor import JobDescriptionProcessor, process_job_description
from .matcher import CandidateJobMatcher, match_candidate_to_job
from .router import router
from .schemas import (
    CandidateComparisonItem,
    CandidateComparisonRequest,
    CandidateComparisonResponse,
    CandidateEvidence,
    EducationMatch,
    ExperienceMatch,
    JobDescriptionInput,
    JobRequirements,
    MatchFeatures,
    ScoreBreakdown,
    ScreeningRequest,
    ScreeningResult,
    ScreeningSummaryResponse,
)
from .screening_agent import CandidateScreeningAgent, screen_candidate, screen_candidates

__all__ = [
    "CandidateComparisonItem",
    "CandidateComparisonRequest",
    "CandidateComparisonResponse",
    "CandidateEvidence",
    "CandidateJobMatcher",
    "CandidateScreeningAgent",
    "EducationMatch",
    "ExperienceMatch",
    "GeminiScreeningClient",
    "GeminiScreeningError",
    "JobDescriptionInput",
    "JobDescriptionProcessor",
    "JobRequirements",
    "MatchFeatures",
    "ScoreBreakdown",
    "ScreeningConfig",
    "ScreeningRequest",
    "ScreeningResult",
    "ScreeningSummaryResponse",
    "match_candidate_to_job",
    "process_job_description",
    "router",
    "screen_candidate",
    "screen_candidates",
]
