"""FastAPI router helpers matching `API_CONTRACTS.md` (ready for M3 to mount).

Exposes:
- POST /jobs/{job_id}/screen
- POST /jobs/{job_id}/compare
- POST /jobs/analyze
"""

from __future__ import annotations

from fastapi import APIRouter

from .job_processor import process_job_description
from .schemas import (
    CandidateComparisonRequest,
    CandidateComparisonResponse,
    JobDescriptionInput,
    JobRequirements,
    ScreeningRequest,
    ScreeningSummaryResponse,
)
from .screening_agent import CandidateScreeningAgent

router = APIRouter(prefix="/jobs", tags=["ai-screening"])


@router.post("/analyze", response_model=JobRequirements)
def analyze_job_description(job: JobDescriptionInput) -> JobRequirements:
    """Parse a job description into structured skills, education, and experience criteria."""
    return process_job_description(job)


@router.post("/{job_id}/screen", response_model=ScreeningSummaryResponse)
def screen_candidates_for_job(job_id: str, payload: ScreeningRequest) -> ScreeningSummaryResponse:
    """Run the LangGraph screening agent for one or more candidates against a job."""
    job = payload.job.model_copy(update={"job_id": job_id})
    agent = CandidateScreeningAgent()
    return agent.screen_batch(job, payload.candidates)


@router.post("/{job_id}/compare", response_model=CandidateComparisonResponse)
def compare_candidates_for_job(
    job_id: str,
    payload: CandidateComparisonRequest,
) -> CandidateComparisonResponse:
    """Compare and rank multiple candidates side by side for a job description."""
    job = payload.job.model_copy(update={"job_id": job_id})
    agent = CandidateScreeningAgent()
    return agent.compare(job, payload.candidates)
