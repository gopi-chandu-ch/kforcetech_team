from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_SUPER_ADMIN, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import ApprovalHistory, Employee
from app.services.workflow import history_dict

router = APIRouter(prefix="/api/v1/approval-history", tags=["approval history"])
manager_roles = {ROLE_MANAGER, ROLE_SUPER_ADMIN}


def _scoped(query, actor: Employee):
    if normalize_role(actor.role) not in manager_roles:
        query = query.where(ApprovalHistory.recruiter_id == actor.id)
    return query


@router.get("")
def list_history(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    query = _scoped(select(ApprovalHistory), actor)
    rows = db.execute(
        query.order_by(ApprovalHistory.decided_at.desc(), ApprovalHistory.id.desc())
        .offset(offset)
        .limit(limit)
    ).scalars().all()
    return {"history": [history_dict(row) for row in rows], "limit": limit, "offset": offset}


@router.get("/candidate/{candidate_id}")
def history_for_candidate(
    candidate_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    query = _scoped(
        select(ApprovalHistory).where(ApprovalHistory.candidate_id == str(candidate_id)),
        actor,
    )
    rows = db.execute(query.order_by(ApprovalHistory.decided_at.desc())).scalars().all()
    return {"history": [history_dict(row) for row in rows]}


@router.get("/reviewer/{user_id}")
def history_for_reviewer(
    user_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    if normalize_role(actor.role) not in manager_roles and str(actor.id) != str(user_id):
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    rows = db.execute(
        select(ApprovalHistory)
        .where(ApprovalHistory.reviewer_id == str(user_id))
        .order_by(ApprovalHistory.decided_at.desc())
    ).scalars().all()
    return {"history": [history_dict(row) for row in rows]}


@router.get("/{history_id}")
def get_history(
    history_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    row = db.get(ApprovalHistory, str(history_id))
    if row is None:
        raise HTTPException(status_code=404, detail="Approval history record not found.")
    if normalize_role(actor.role) not in manager_roles and row.recruiter_id != actor.id:
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    return {"history": history_dict(row)}
