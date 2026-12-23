"""Candidate listing, detail retrieval, and deletion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from ..database import HireWiseDatabase
from ..schemas import (
    CandidateListResponse,
    CandidateRecordResponse,
    ErrorDetail,
    ErrorResponse,
)

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.get(
    "",
    response_model=CandidateListResponse,
    summary="List all extracted candidate profiles",
)
def list_candidates(request: Request) -> CandidateListResponse:
    db: HireWiseDatabase = request.app.state.db
    records = db.list_candidates()
    return CandidateListResponse(
        total=len(records),
        candidates=[CandidateRecordResponse(**rec) for rec in records],
    )


@router.get(
    "/{candidate_id}",
    response_model=CandidateRecordResponse,
    responses={404: {"model": ErrorResponse, "description": "Candidate not found"}},
    summary="Get a candidate profile by ID",
)
def get_candidate(candidate_id: str, request: Request) -> CandidateRecordResponse | JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    record = db.get_candidate(candidate_id)
    if record is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=ErrorResponse(
                error=ErrorDetail(
                    code="NOT_FOUND",
                    message=f"Candidate '{candidate_id}' was not found.",
                )
            ).model_dump(),
        )
    return CandidateRecordResponse(**record)


@router.delete(
    "/{candidate_id}",
    responses={404: {"model": ErrorResponse, "description": "Candidate not found"}},
    summary="Delete a candidate and associated screening records",
)
def delete_candidate(candidate_id: str, request: Request) -> JSONResponse:
    db: HireWiseDatabase = request.app.state.db
    deleted = db.delete_candidate(candidate_id)
    if not deleted:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=ErrorResponse(
                error=ErrorDetail(
                    code="NOT_FOUND",
                    message=f"Candidate '{candidate_id}' was not found.",
                )
            ).model_dump(),
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"deleted": True, "candidate_id": candidate_id},
    )
