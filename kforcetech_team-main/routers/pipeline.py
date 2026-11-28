from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database.connection import get_db
from models.candidate import Candidate
from schemas.candidates import (
    CandidateResponse,
    PipelineHistoryResponse,
    PipelineStage,
    StageUpdate,
)
from services import candidates as candidate_service

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


def _candidate_or_404(db: Session, candidate_id: int) -> Candidate:
    candidate = candidate_service.get_candidate(db, candidate_id)
    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found."
        )
    return candidate


@router.get("/stages", response_model=list[str])
def list_pipeline_stages() -> list[str]:
    return [stage.value for stage in PipelineStage]


@router.get("/", response_model=list[CandidateResponse])
def list_pipeline(
    stage: PipelineStage | None = None,
    recruiter_id: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CandidateResponse]:
    return candidate_service.list_candidates(
        db, stage=stage, recruiter_id=recruiter_id, offset=offset, limit=limit
    )


@router.get("/search", response_model=list[CandidateResponse])
def search_pipeline(
    q: str | None = None,
    stage: PipelineStage | None = None,
    recruiter_id: str | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CandidateResponse]:
    return candidate_service.list_candidates(
        db,
        query=q,
        stage=stage,
        recruiter_id=recruiter_id,
        offset=offset,
        limit=limit,
    )


@router.get("/{candidate_id}/history", response_model=list[PipelineHistoryResponse])
def pipeline_history(
    candidate_id: int, db: Session = Depends(get_db)
) -> list[PipelineHistoryResponse]:
    _candidate_or_404(db, candidate_id)
    return candidate_service.get_pipeline_history(db, candidate_id)


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_pipeline_candidate(
    candidate_id: int, db: Session = Depends(get_db)
) -> CandidateResponse:
    return _candidate_or_404(db, candidate_id)


@router.patch("/{candidate_id}/stage", response_model=CandidateResponse)
def move_candidate(
    candidate_id: int,
    data: StageUpdate,
    db: Session = Depends(get_db),
) -> CandidateResponse:
    candidate = _candidate_or_404(db, candidate_id)
    return candidate_service.update_stage(db, candidate, data.stage)
