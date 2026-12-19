from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_RECRUITER, ROLE_SUPER_ADMIN, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Approval, ApprovalHistory, Candidate, Employee
from app.services.workflow import APPROVAL_LABELS, latest_approvals_query, recruiter_metrics

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])
manager_roles = {ROLE_MANAGER, ROLE_SUPER_ADMIN}


def _summary(db: Session, employee_id: str | None = None):
    candidate_query = select(Candidate)
    if employee_id:
        candidate_query = candidate_query.where(Candidate.submitted_by_employee_id == employee_id)
    candidates = db.execute(candidate_query).scalars().all()
    stages: dict[str, int] = {}
    for candidate in candidates:
        stages[candidate.stage] = stages.get(candidate.stage, 0) + 1

    latest = latest_approvals_query()
    approval_query = (
        select(latest.c.status, func.count())
        .select_from(latest.join(Candidate, Candidate.id == latest.c.candidate_id))
        .group_by(latest.c.status)
    )
    if employee_id:
        approval_query = approval_query.where(Candidate.submitted_by_employee_id == employee_id)
    approval_counts = {status: count for status, count in db.execute(approval_query)}
    status_counts = {
        APPROVAL_LABELS[key]: int(approval_counts.get(key, 0))
        for key in ("pending", "approved", "rejected", "changes_requested")
    }
    pending_query = select(func.count(Approval.id)).where(Approval.status == "pending")
    if employee_id:
        pending_query = pending_query.where(Approval.requested_by_employee_id == employee_id)
    pending_items = db.execute(pending_query).scalar_one()
    recent_query = select(ApprovalHistory).order_by(ApprovalHistory.decided_at.desc()).limit(5)
    if employee_id:
        recent_query = select(ApprovalHistory).where(
            ApprovalHistory.recruiter_id == employee_id
        ).order_by(ApprovalHistory.decided_at.desc()).limit(5)
    recent = db.execute(recent_query).scalars().all()
    return {
        "total_candidates": len(candidates),
        "candidate_stages": stages,
        "approval_status": status_counts,
        "pending_approval_items": int(pending_items),
        "recent_decisions": [
            {
                "candidate_id": row.candidate_id,
                "decision": row.decision,
                "comments": row.comments,
                "timestamp": row.decided_at,
            }
            for row in recent
        ],
    }


@router.get("/recruiter")
def recruiter_dashboard(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    if normalize_role(actor.role) not in {ROLE_RECRUITER, *manager_roles}:
        raise HTTPException(status_code=403, detail="Recruiter dashboard access required.")
    metrics = recruiter_metrics(db, actor.id)
    return {"user": {"id": actor.id, "name": actor.full_name, "role": normalize_role(actor.role)}, **_summary(db, actor.id), "metrics": metrics}


@router.get("/manager")
def manager_dashboard(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    if normalize_role(actor.role) not in manager_roles:
        raise HTTPException(status_code=403, detail="Manager dashboard access required.")
    return {"user": {"id": actor.id, "name": actor.full_name, "role": normalize_role(actor.role)}, **_summary(db)}


@router.get("/super-admin")
def super_admin_dashboard(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    if normalize_role(actor.role) != ROLE_SUPER_ADMIN:
        raise HTTPException(status_code=403, detail="Super administrator dashboard access required.")
    recruiter_count = db.execute(
        select(func.count(Employee.id)).where(
            func.lower(Employee.role) == "recruiter",
            Employee.is_active.is_(True),
        )
    ).scalar_one()
    return {"user": {"id": actor.id, "name": actor.full_name, "role": normalize_role(actor.role)}, **_summary(db), "active_recruiters": int(recruiter_count)}


@router.get("/summary")
def summary(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    role = normalize_role(actor.role)
    if role == ROLE_RECRUITER:
        return _summary(db, actor.id)
    if role in manager_roles:
        return _summary(db)
    raise HTTPException(status_code=403, detail="Insufficient permissions.")
