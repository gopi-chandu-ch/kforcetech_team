from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from models.candidate import Candidate, PipelineHistory
from schemas.candidates import (
    CandidateCreate,
    CandidateStatus,
    CandidateUpdate,
    PipelineStage,
)


def create_candidate(db: Session, data: CandidateCreate) -> Candidate:
    values = data.model_dump()
    values["email"] = data.email.strip().lower()
    candidate = Candidate(**values)
    db.add(candidate)
    db.flush()
    db.add(
        PipelineHistory(
            candidate_id=candidate.id,
            from_stage=None,
            to_stage=PipelineStage.SOURCING,
        )
    )
    db.commit()
    db.refresh(candidate)
    return candidate


def get_candidate(db: Session, candidate_id: int) -> Candidate | None:
    return db.get(Candidate, candidate_id)


def list_candidates(
    db: Session,
    *,
    query: str | None = None,
    status: CandidateStatus | None = None,
    recruiter_id: str | None = None,
    stage: PipelineStage | None = None,
    offset: int = 0,
    limit: int = 50,
) -> list[Candidate]:
    statement = select(Candidate)
    if query:
        pattern = f"%{query.strip()}%"
        statement = statement.where(
            or_(
                Candidate.first_name.ilike(pattern),
                Candidate.last_name.ilike(pattern),
                Candidate.email.ilike(pattern),
                Candidate.phone.ilike(pattern),
            )
        )
    if status is not None:
        statement = statement.where(Candidate.status == status)
    if recruiter_id is not None:
        statement = statement.where(Candidate.recruiter_id == recruiter_id)
    if stage is not None:
        statement = statement.where(Candidate.stage == stage)
    statement = statement.order_by(Candidate.id).offset(offset).limit(limit)
    return list(db.scalars(statement))


def update_candidate(
    db: Session, candidate: Candidate, data: CandidateUpdate
) -> Candidate:
    for field, value in data.model_dump(exclude_unset=True).items():
        if field == "email" and value is not None:
            value = value.strip().lower()
        setattr(candidate, field, value)
    db.commit()
    db.refresh(candidate)
    return candidate


def delete_candidate(db: Session, candidate: Candidate) -> None:
    db.delete(candidate)
    db.commit()


def update_candidate_status(
    db: Session, candidate: Candidate, status: CandidateStatus
) -> Candidate:
    candidate.status = status
    db.commit()
    db.refresh(candidate)
    return candidate


def assign_recruiter(
    db: Session, candidate: Candidate, recruiter_id: str | None
) -> Candidate:
    candidate.recruiter_id = recruiter_id
    db.commit()
    db.refresh(candidate)
    return candidate


def update_stage(
    db: Session, candidate: Candidate, stage: PipelineStage
) -> Candidate:
    if candidate.stage != stage:
        db.add(
            PipelineHistory(
                candidate_id=candidate.id,
                from_stage=candidate.stage,
                to_stage=stage,
            )
        )
        candidate.stage = stage
        db.commit()
        db.refresh(candidate)
    return candidate


def get_pipeline_history(db: Session, candidate_id: int) -> list[PipelineHistory]:
    statement = (
        select(PipelineHistory)
        .where(PipelineHistory.candidate_id == candidate_id)
        .order_by(PipelineHistory.changed_at, PipelineHistory.id)
    )
    return list(db.scalars(statement))
