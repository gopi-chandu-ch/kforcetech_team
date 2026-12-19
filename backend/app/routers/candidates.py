from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from psycopg2 import errors
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..dependencies.authorization import require_roles
from ..core.permissions import ROLE_MANAGER, ROLE_RECRUITER, ROLE_SUPER_ADMIN, normalize_role
from ..database.session import get_db
from ..dependencies.authentication import get_current_active_user
from ..models.entities import Approval, CandidateActivity, Employee
from ..models.candidate import (
    CandidateCreate,
    CandidateListResponse,
    CandidateResponse,
    CandidateStage,
    CandidateUpdate,
)
from ..services.candidate_service import CandidateService
from ..schemas.candidate_management import (
    CandidateActivityRecord as ManagementCandidateActivityRecord,
    CandidateAssignment,
    CandidateCreate as ManagementCandidateCreate,
    CandidateEnvelope,
    CandidatePage,
    CandidateStatusUpdate,
    CandidateUpdate as ManagementCandidateUpdate,
)
from ..services.candidate_management import (
    candidate_management,
    record_candidate_activity,
)
from ..services.event_bus import live_events

router = APIRouter(
    prefix="/api/candidates",
    tags=["candidates"],
    dependencies=[Depends(require_roles(ROLE_SUPER_ADMIN, ROLE_MANAGER))],
)
candidates = CandidateService()
management_router = APIRouter(prefix="/api/v1/candidates", tags=["candidate-management"])


def raise_database_error(error: Exception) -> HTTPException:
    if isinstance(error, errors.ForeignKeyViolation):
        return HTTPException(
            status_code=400,
            detail="The submitted-by employee does not exist.",
        )
    if isinstance(error, errors.CheckViolation):
        return HTTPException(status_code=400, detail="Candidate data violates a database constraint.")
    code = getattr(error, "pgcode", None)
    print(f"Candidate database operation failed ({code or type(error).__name__}).")
    return HTTPException(status_code=500, detail="Candidate operation failed.")


@router.get("", response_model=CandidateListResponse)
def list_candidates(
    q: str | None = Query(default=None, max_length=120),
    stage: CandidateStage | None = None,
    source: str | None = Query(default=None, max_length=160),
) -> dict[str, list[dict[str, Any]]]:
    try:
        result = candidates.list(query=q, stage=stage, source=source)
        return {"candidates": result}
    except Exception as error:
        raise raise_database_error(error) from None


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(candidate_id: UUID) -> dict[str, Any]:
    try:
        candidate = candidates.get(candidate_id)
    except Exception as error:
        raise raise_database_error(error) from None
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {"candidate": candidate}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=CandidateResponse,
)
def create_candidate(candidate: CandidateCreate) -> dict[str, Any]:
    try:
        result = candidates.create(candidate.model_dump())
        return {"candidate": result}
    except Exception as error:
        raise raise_database_error(error) from None


@router.patch("/{candidate_id}", response_model=CandidateResponse)
def update_candidate(
    candidate_id: UUID,
    candidate: CandidateUpdate,
) -> dict[str, Any]:
    try:
        values = candidate.fields_to_update()
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from None
    try:
        result = candidates.update(candidate_id, values)
    except Exception as error:
        raise raise_database_error(error) from None
    if result is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {"candidate": result}


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_candidate(candidate_id: UUID) -> Response:
    try:
        deleted = candidates.delete(candidate_id)
    except Exception as error:
        raise raise_database_error(error) from None
    if not deleted:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _management_list(
    *,
    q: str | None,
    stage: str | None,
    target_client: str | None,
    h1b_status: str | None = None,
    stamping_status: str | None = None,
    skill: str | None = None,
    min_experience: float | None = None,
    location: str | None = None,
    recruiter_id: UUID | None,
    approval_status: Literal[
        "Pending Approval", "Approved", "Rejected", "Changes Requested"
    ]
    | None,
    sort_by: Literal[
        "created_at", "updated_at", "full_name", "email", "stage", "submission_date"
    ],
    sort_order: Literal["asc", "desc"],
    page: int,
    page_size: int,
    my_candidates: bool,
    actor: Employee,
    db: Session,
) -> dict[str, Any]:
    rows, total = candidate_management.list_candidates(
        db,
        actor,
        query=q,
        stage=stage,
        target_client=target_client,
        h1b_status=h1b_status,
        stamping_status=stamping_status,
        skill=skill,
        min_experience=min_experience,
        location=location,
        recruiter_id=str(recruiter_id) if recruiter_id else None,
        approval_status=approval_status,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
        my_candidates=my_candidates,
    )
    return {
        "candidates": [
            candidate_management.serialize_candidate(db, row) for row in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@management_router.get("", response_model=CandidatePage)
def list_managed_candidates(
    q: str | None = Query(default=None, max_length=120),
    stage: Literal["new", "review", "interview", "selected", "rejected"] | None = None,
    target_client: str | None = Query(default=None, max_length=200),
    h1b_status: str | None = Query(default=None, max_length=120),
    stamping_status: str | None = Query(default=None, max_length=120),
    skill: str | None = Query(default=None, max_length=120),
    min_experience: float | None = Query(default=None, ge=0, le=80),
    location: str | None = Query(default=None, max_length=200),
    recruiter_id: UUID | None = None,
    approval_status: Literal[
        "Pending Approval", "Approved", "Rejected", "Changes Requested"
    ]
    | None = None,
    sort_by: Literal[
        "created_at", "updated_at", "full_name", "email", "stage", "submission_date"
    ] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    return _management_list(
        q=q,
        stage=stage,
        target_client=target_client,
        h1b_status=h1b_status,
        stamping_status=stamping_status,
        skill=skill,
        min_experience=min_experience,
        location=location,
        recruiter_id=recruiter_id,
        approval_status=approval_status,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
        my_candidates=False,
        actor=actor,
        db=db,
    )


@management_router.get("/search", response_model=CandidatePage)
def search_managed_candidates(
    q: str = Query(min_length=1, max_length=120),
    stage: Literal["new", "review", "interview", "selected", "rejected"] | None = None,
    target_client: str | None = Query(default=None, max_length=200),
    h1b_status: str | None = Query(default=None, max_length=120),
    stamping_status: str | None = Query(default=None, max_length=120),
    skill: str | None = Query(default=None, max_length=120),
    min_experience: float | None = Query(default=None, ge=0, le=80),
    location: str | None = Query(default=None, max_length=200),
    recruiter_id: UUID | None = None,
    approval_status: Literal[
        "Pending Approval", "Approved", "Rejected", "Changes Requested"
    ]
    | None = None,
    sort_by: Literal[
        "created_at", "updated_at", "full_name", "email", "stage", "submission_date"
    ] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    return _management_list(
        q=q,
        stage=stage,
        target_client=target_client,
        h1b_status=h1b_status,
        stamping_status=stamping_status,
        skill=skill,
        min_experience=min_experience,
        location=location,
        recruiter_id=recruiter_id,
        approval_status=approval_status,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
        my_candidates=False,
        actor=actor,
        db=db,
    )


@management_router.get("/my-candidates", response_model=CandidatePage)
def list_my_candidates(
    q: str | None = Query(default=None, max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    return _management_list(
        q=q,
        stage=None,
        target_client=None,
        recruiter_id=None,
        approval_status=None,
        sort_by="created_at",
        sort_order="desc",
        page=page,
        page_size=page_size,
        my_candidates=True,
        actor=actor,
        db=db,
    )


@management_router.post(
    "",
    response_model=CandidateEnvelope,
    status_code=status.HTTP_201_CREATED,
)
def create_managed_candidate(
    payload: ManagementCandidateCreate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    values = payload.model_dump()
    if values["full_name"] is None or values["email"] is None:
        raise HTTPException(status_code=422, detail="Full name and email are required.")
    candidate = candidate_management.create_candidate(db, actor, values)
    db.commit()
    live_events.publish("candidates")
    return {"candidate": candidate_management.serialize_candidate(db, candidate)}


@management_router.get("/{candidate_id}", response_model=CandidateEnvelope)
def get_managed_candidate(
    candidate_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    return {"candidate": candidate_management.serialize_candidate(db, candidate)}


@management_router.put("/{candidate_id}", response_model=CandidateEnvelope)
def update_managed_candidate(
    candidate_id: UUID,
    payload: ManagementCandidateUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    try:
        values = payload.fields_to_update()
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    candidate = candidate_management.update_candidate(db, actor, candidate, values)
    db.commit()
    live_events.publish("candidates")
    return {"candidate": candidate_management.serialize_candidate(db, candidate)}


@management_router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_managed_candidate(
    candidate_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> Response:
    if normalize_role(actor.role) not in {
        ROLE_SUPER_ADMIN,
        ROLE_MANAGER,
        ROLE_RECRUITER,
    }:
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    candidate_management.archive_candidate(db, actor, candidate)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@management_router.patch("/{candidate_id}/assign", response_model=CandidateEnvelope)
def assign_managed_candidate(
    candidate_id: UUID,
    payload: CandidateAssignment,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    candidate = candidate_management.assign_candidate(
        db,
        actor,
        candidate,
        str(payload.recruiter_id) if payload.recruiter_id else None,
    )
    return {"candidate": candidate_management.serialize_candidate(db, candidate)}


@management_router.patch("/{candidate_id}/status", response_model=CandidateEnvelope)
def update_managed_candidate_status(
    candidate_id: UUID,
    payload: CandidateStatusUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    if payload.status == "Pending Approval":
        from .approvals import submit_candidate

        approval = submit_candidate(candidate_id, db, actor)
        record_candidate_activity(
            db,
            candidate_id=candidate.id,
            actor_id=actor.id,
            action="approval_submitted",
            details={"approval_id": approval["id"], "status": payload.status},
        )
    else:
        if normalize_role(actor.role) not in {ROLE_SUPER_ADMIN, ROLE_MANAGER}:
            raise HTTPException(
                status_code=403,
                detail="Only managers and super admins may decide approvals.",
            )
        from .approvals import _record_decision
        from ..schemas.workflow import ReviewDecision

        pending = db.execute(
            select(Approval)
            .where(Approval.candidate_id == candidate.id, Approval.status == "pending")
            .order_by(Approval.created_at.desc(), Approval.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if pending is None:
            raise HTTPException(
                status_code=409,
                detail="Candidate does not have a pending approval.",
            )
        status_value = {
            "Approved": "approved",
            "Rejected": "rejected",
            "Changes Requested": "changes_requested",
        }[payload.status]
        approval = _record_decision(
            UUID(pending.id),
            status_value,
            ReviewDecision(comments=payload.comments),
            actor,
            db,
        )
        record_candidate_activity(
            db,
            candidate_id=candidate.id,
            actor_id=actor.id,
            action="approval_status_changed",
            details={"approval_id": approval["id"], "status": payload.status},
        )
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    db.commit()
    live_events.publish("candidates")
    live_events.publish("approvals")
    live_events.publish("notifications")
    return {"candidate": candidate_management.serialize_candidate(db, candidate)}


@management_router.get(
    "/{candidate_id}/activity",
    response_model=list[ManagementCandidateActivityRecord],
)
def get_candidate_activity(
    candidate_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> list[dict[str, Any]]:
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    rows = db.execute(
        select(CandidateActivity)
        .where(CandidateActivity.candidate_id == candidate.id)
        .order_by(CandidateActivity.created_at.desc(), CandidateActivity.id)
        .limit(200)
    ).scalars()
    return [
        {
            "id": row.id,
            "action": row.action,
            "details": row.details,
            "actor_employee_id": row.actor_employee_id,
            "created_at": row.created_at,
        }
        for row in rows
    ]
