from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.connection import get_db
from models.candidate import Candidate
from schemas.candidates import (
    CandidateCreate,
    CandidateResponse,
    CandidateStatus,
    CandidateStatusUpdate,
    CandidateUpdate,
    PipelineStage,
    RecruiterAssignment,
)
from services import candidates as candidate_service

router = APIRouter(tags=["candidates"])


def _candidate_or_404(db: Session, candidate_id: int) -> Candidate:
    candidate = candidate_service.get_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found."
        )
    return candidate


def _handle_duplicate_email(db: Session, exc: IntegrityError) -> NoReturn:
    db.rollback()
    if "candidates.email" in str(exc.orig).lower() or "unique" in str(
        exc.orig
    ).lower():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A candidate with this email already exists.",
        ) from exc
    raise exc


@router.post("/", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def create_candidate(
    data: CandidateCreate, db: Session = Depends(get_db)
) -> CandidateResponse:
    try:
        return candidate_service.create_candidate(db, data)
    except IntegrityError as exc:
        _handle_duplicate_email(db, exc)


@router.get("/", response_model=list[CandidateResponse])
def list_candidates(
    status_filter: CandidateStatus | None = Query(default=None, alias="status"),
    recruiter_id: str | None = None,
    stage: PipelineStage | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CandidateResponse]:
    return candidate_service.list_candidates(
        db,
        status=status_filter,
        recruiter_id=recruiter_id,
        stage=stage,
        offset=offset,
        limit=limit,
    )


@router.get("/search", response_model=list[CandidateResponse])
def search_candidates(
    q: str = Query(min_length=1, max_length=320),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CandidateResponse]:
    return candidate_service.list_candidates(db, query=q, offset=offset, limit=limit)


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(
    candidate_id: int, db: Session = Depends(get_db)
) -> CandidateResponse:
    return _candidate_or_404(db, candidate_id)


@router.put("/{candidate_id}", response_model=CandidateResponse)
def update_candidate(
    candidate_id: int,
    data: CandidateUpdate,
    db: Session = Depends(get_db),
) -> CandidateResponse:
    candidate = _candidate_or_404(db, candidate_id)
    try:
        return candidate_service.update_candidate(db, candidate, data)
    except IntegrityError as exc:
        _handle_duplicate_email(db, exc)


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)) -> None:
    candidate_service.delete_candidate(db, _candidate_or_404(db, candidate_id))


@router.patch("/{candidate_id}/status", response_model=CandidateResponse)
def update_candidate_status(
    candidate_id: int,
    data: CandidateStatusUpdate,
    db: Session = Depends(get_db),
) -> CandidateResponse:
    candidate = _candidate_or_404(db, candidate_id)
    return candidate_service.update_candidate_status(db, candidate, data.status)


@router.patch("/{candidate_id}/assign", response_model=CandidateResponse)
def assign_recruiter(
    candidate_id: int,
    data: RecruiterAssignment,
    db: Session = Depends(get_db),
) -> CandidateResponse:
    candidate = _candidate_or_404(db, candidate_id)
    return candidate_service.assign_recruiter(db, candidate, data.recruiter_id)
