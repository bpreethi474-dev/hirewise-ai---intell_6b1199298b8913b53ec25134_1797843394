"""Job management and AI screening routes integrating M2's `ai_screening` module."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from ..config import ensure_module_paths
from ..database import HireWiseDatabase
from ..schemas import (
    CandidateComparisonResponse,
    CompareJobRequest,
    ErrorDetail,
    ErrorResponse,
    JobCreateRequest,
    JobDescriptionInput,
    JobListResponse,
    JobRecordResponse,
    JobRequirements,
    JobUpdateRequest,
    ScreenJobRequest,
    ScreeningResultsListResponse,
    ScreeningResultWithMeta,
    ScreeningSummaryResponse,
)

ensure_module_paths()

from ai_screening.job_processor import process_job_description  # noqa: E402
from ai_screening.screening_agent import CandidateScreeningAgent  # noqa: E402

router = APIRouter(prefix="/jobs", tags=["jobs & ai-screening"])


def _error(status_code: int, code: str, message: str, details: list[str] | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(
            error=ErrorDetail(code=code, message=message, details=details or [])
        ).model_dump(),
    )


def _job_record_to_input(job_rec: dict[str, Any]) -> JobDescriptionInput:
    return JobDescriptionInput(
        job_id=job_rec["job_id"],
        title=job_rec["title"],
        description=job_rec["description"],
        required_skills=job_rec.get("required_skills", []),
        preferred_skills=job_rec.get("preferred_skills", []),
        education_requirements=job_rec.get("education_requirements", []),
        experience_requirements=job_rec.get("experience_requirements"),
        min_years_experience=job_rec.get("min_years_experience"),
        responsibilities=job_rec.get("responsibilities", []),
        selection_criteria=job_rec.get("selection_criteria", []),
    )


@router.post(
    "/analyze",
    response_model=JobRequirements,
    summary="Analyze a job description into structured criteria (M2)",
)
def analyze_job(job: JobDescriptionInput) -> JobRequirements:
    """Delegate JD parsing to M2's `process_job_description`."""
    return process_job_description(job)


@router.post(
    "",
    response_model=JobRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create and persist a job description",
)
def create_job(payload: JobCreateRequest, request: Request) -> JobRecordResponse:
    db: HireWiseDatabase = request.app.state.db
    analyzed = process_job_description(
        JobDescriptionInput(
            job_id="temp",
            title=payload.title,
            description=payload.description,
            required_skills=payload.required_skills,
            preferred_skills=payload.preferred_skills,
            education_requirements=payload.education_requirements,
            experience_requirements=payload.experience_requirements,
            min_years_experience=payload.min_years_experience,
            responsibilities=payload.responsibilities,
            selection_criteria=payload.selection_criteria,
        )
    )
    record = db.create_job(
        {
            "title": payload.title.strip(),
            "description": payload.description.strip(),
            "required_skills": payload.required_skills or analyzed.required_skills,
            "preferred_skills": payload.preferred_skills or analyzed.preferred_skills,
            "education_requirements": payload.education_requirements
            or analyzed.education_requirements,
            "experience_requirements": payload.experience_requirements
            or analyzed.experience_level,
            "min_years_experience": payload.min_years_experience
            if payload.min_years_experience is not None
            else analyzed.min_years_experience,
            "responsibilities": payload.responsibilities or analyzed.responsibilities,
            "selection_criteria": payload.selection_criteria or analyzed.selection_criteria,
            "warnings": analyzed.warnings,
        }
    )
    return JobRecordResponse(**record)


@router.get(
    "",
    response_model=JobListResponse,
    summary="List all job descriptions",
)
def list_jobs(request: Request) -> JobListResponse:
    db: HireWiseDatabase = request.app.state.db
    jobs = db.list_jobs()
    return JobListResponse(
        total=len(jobs),
        jobs=[JobRecordResponse(**j) for j in jobs],
    )


@router.get(
    "/{job_id}",
    response_model=JobRecordResponse,
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
    summary="Get a job description by ID",
)
def get_job(job_id: str, request: Request) -> JobRecordResponse | JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    record = db.get_job(job_id)
    if record is None:
        return _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", f"Job '{job_id}' was not found.")
    return JobRecordResponse(**record)


@router.put(
    "/{job_id}",
    response_model=JobRecordResponse,
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
    summary="Update a job description",
)
def update_job(
    job_id: str,
    payload: JobUpdateRequest,
    request: Request,
) -> JobRecordResponse | JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    existing = db.get_job(job_id)
    if existing is None:
        return _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", f"Job '{job_id}' was not found.")

    updates = payload.model_dump(exclude_unset=True)
    if "description" in updates or "title" in updates:
        merged_input = JobDescriptionInput(
            job_id=job_id,
            title=updates.get("title", existing["title"]),
            description=updates.get("description", existing["description"]),
            required_skills=updates.get("required_skills", existing["required_skills"]),
            preferred_skills=updates.get("preferred_skills", existing["preferred_skills"]),
            education_requirements=updates.get(
                "education_requirements", existing["education_requirements"]
            ),
            experience_requirements=updates.get(
                "experience_requirements", existing["experience_requirements"]
            ),
            min_years_experience=updates.get(
                "min_years_experience", existing["min_years_experience"]
            ),
            responsibilities=updates.get("responsibilities", existing["responsibilities"]),
            selection_criteria=updates.get("selection_criteria", existing["selection_criteria"]),
        )
        analyzed = process_job_description(merged_input)
        updates.setdefault("warnings", analyzed.warnings)

    updated = db.update_job(job_id, updates)
    return JobRecordResponse(**updated)


@router.delete(
    "/{job_id}",
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
    summary="Delete a job description and its screening results",
)
def delete_job(job_id: str, request: Request) -> JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    deleted = db.delete_job(job_id)
    if not deleted:
        return _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", f"Job '{job_id}' was not found.")
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"deleted": True, "job_id": job_id},
    )


def _resolve_job_and_candidates(
    job_id: str,
    payload: ScreenJobRequest | CompareJobRequest,
    db: HireWiseDatabase,
) -> tuple[JobDescriptionInput | None, list[dict[str, Any]], JSONResponse | None]:
    stored_job = db.get_job(job_id)
    if payload.job is not None:
        job_input = payload.job.model_copy(update={"job_id": job_id})
    elif stored_job is not None:
        job_input = _job_record_to_input(stored_job)
    else:
        return None, [], _error(
            status.HTTP_404_NOT_FOUND,
            "NOT_FOUND",
            f"Job '{job_id}' was not found. Create the job first or include a 'job' payload.",
        )

    if payload.candidates is not None:
        candidates = payload.candidates
    elif payload.candidate_ids is not None:
        candidates = db.get_candidates_by_ids(payload.candidate_ids)
        missing = set(payload.candidate_ids) - {c["candidate_id"] for c in candidates}
        if not candidates:
            return None, [], _error(
                status.HTTP_404_NOT_FOUND,
                "NOT_FOUND",
                "None of the requested candidates were found.",
                details=sorted(missing),
            )
    else:
        candidates = db.list_candidates()

    if not candidates:
        return None, [], _error(
            status.HTTP_400_BAD_REQUEST,
            "NO_CANDIDATES",
            "No candidates available to screen. Upload at least one resume first.",
        )

    return job_input, candidates, None


@router.post(
    "/{job_id}/screen",
    response_model=ScreeningSummaryResponse,
    responses={
        400: {"model": ErrorResponse, "description": "No candidates to screen"},
        404: {"model": ErrorResponse, "description": "Job or candidates not found"},
        502: {"model": ErrorResponse, "description": "AI screening service error"},
    },
    summary="Screen candidates against a job using M2's LangGraph agent",
)
def screen_candidates_for_job(
    job_id: str,
    payload: ScreenJobRequest,
    request: Request,
) -> ScreeningSummaryResponse | JSONResponse:
    """Invoke M2's `CandidateScreeningAgent.screen_batch` and persist results."""
    db: HireWiseDatabase = request.app.state.db
    job_input, candidates, err = _resolve_job_and_candidates(job_id, payload, db)
    if err is not None:
        return err

    try:
        agent: CandidateScreeningAgent = request.app.state.screening_agent_factory()
        summary = agent.screen_batch(job_input, candidates)
    except Exception as exc:
        return _error(
            status.HTTP_502_BAD_GATEWAY,
            "AI_SERVICE_ERROR",
            "Candidate screening failed while executing the AI workflow.",
            details=[type(exc).__name__],
        )

    # Persist results when the job exists in SQLite
    if db.get_job(job_id) is not None:
        for res in summary.results:
            db.save_screening_result(res.model_dump())

    return summary


@router.get(
    "/{job_id}/results",
    response_model=ScreeningResultsListResponse,
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
    summary="Retrieve ranked screening results for a job",
)
def get_screening_results(
    job_id: str,
    request: Request,
) -> ScreeningResultsListResponse | JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    job = db.get_job(job_id)
    if job is None:
        return _error(status.HTTP_404_NOT_FOUND, "NOT_FOUND", f"Job '{job_id}' was not found.")

    rows = db.get_screening_results(job_id)
    mode = "live" if rows and all(r["model_mode"] == "live" for r in rows) else "mock"
    return ScreeningResultsListResponse(
        job_id=job_id,
        job_title=job["title"],
        total_candidates=len(rows),
        model_mode=mode,
        review_required=True,
        results=[ScreeningResultWithMeta(**r) for r in rows],
    )


@router.post(
    "/{job_id}/compare",
    response_model=CandidateComparisonResponse,
    responses={
        400: {"model": ErrorResponse, "description": "No candidates to compare"},
        404: {"model": ErrorResponse, "description": "Job or candidates not found"},
        502: {"model": ErrorResponse, "description": "AI screening service error"},
    },
    summary="Compare multiple candidates side by side for a job (M2)",
)
def compare_candidates_for_job(
    job_id: str,
    payload: CompareJobRequest,
    request: Request,
) -> CandidateComparisonResponse | JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    job_input, candidates, err = _resolve_job_and_candidates(job_id, payload, db)
    if err is not None:
        return err

    try:
        agent: CandidateScreeningAgent = request.app.state.screening_agent_factory()
        return agent.compare(job_input, candidates)
    except Exception as exc:
        return _error(
            status.HTTP_502_BAD_GATEWAY,
            "AI_SERVICE_ERROR",
            "Candidate comparison failed while executing the AI workflow.",
            details=[type(exc).__name__],
        )
