from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_RECRUITER, ROLE_SUPER_ADMIN, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Employee
from app.services.workflow import recruiter_metrics

router = APIRouter(prefix="/api/v1/recruiter-metrics", tags=["recruiter metrics"])
manager_roles = {ROLE_MANAGER, ROLE_SUPER_ADMIN}


def _can_view(actor: Employee, recruiter_id: str) -> bool:
    return normalize_role(actor.role) in manager_roles or str(actor.id) == recruiter_id


def _metrics_row(db: Session, employee: Employee):
    return {
        **recruiter_metrics(db, employee.id),
        "recruiter_name": employee.full_name,
        "recruiter_email": employee.email,
        "role": normalize_role(employee.role),
        "is_active": employee.is_active,
    }


@router.get("")
def list_metrics(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    if normalize_role(actor.role) not in manager_roles:
        raise HTTPException(status_code=403, detail="Only managers and administrators can view all recruiter metrics.")
    employees = db.execute(
        select(Employee)
        .where(func.lower(Employee.role) == "recruiter")
        .order_by(Employee.full_name, Employee.id)
        .offset(offset)
        .limit(limit)
    ).scalars().all()
    return {"recruiters": [_metrics_row(db, employee) for employee in employees]}


@router.get("/rankings")
def rankings(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    limit: int = Query(default=100, ge=1, le=500),
):
    if normalize_role(actor.role) not in manager_roles:
        raise HTTPException(status_code=403, detail="Only managers and administrators can view recruiter rankings.")
    employees = db.execute(
        select(Employee)
        .where(func.lower(Employee.role) == "recruiter", Employee.is_active.is_(True))
        .order_by(Employee.full_name, Employee.id)
    ).scalars().all()
    metrics = [_metrics_row(db, employee) for employee in employees]
    metrics.sort(key=lambda row: (row["approval_percentage"], row["approved_count"], row["total_submissions"]), reverse=True)
    return {"rankings": metrics[:limit]}


@router.get("/{recruiter_id}")
def get_metric(
    recruiter_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    if not _can_view(actor, str(recruiter_id)):
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    employee = db.get(Employee, str(recruiter_id))
    if employee is None or normalize_role(employee.role) != ROLE_RECRUITER:
        raise HTTPException(status_code=404, detail="Recruiter not found.")
    return {"recruiter": _metrics_row(db, employee)}
