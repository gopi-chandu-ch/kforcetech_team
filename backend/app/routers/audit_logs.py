from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_SUPER_ADMIN, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import AuditLog, Employee

router = APIRouter(prefix="/api/v1/audit-logs", tags=["audit logs"])
manager_roles = {ROLE_MANAGER, ROLE_SUPER_ADMIN}


def _can_view_actor(actor: Employee, user_id: str | None = None):
    if normalize_role(actor.role) in manager_roles:
        return
    if user_id is not None and str(actor.id) == user_id:
        return
    raise HTTPException(status_code=403, detail="Insufficient permissions.")


def _out(row: AuditLog):
    return {
        "id": row.id,
        "user_id": row.actor_employee_id,
        "action": row.action,
        "entity_type": row.entity_type,
        "entity_id": row.entity_id,
        "metadata": row.metadata_ or {},
        "ip_address": row.ip_address,
        "user_agent": row.user_agent,
        "timestamp": row.created_at,
    }


@router.get("")
def list_audit_logs(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    entity_type: str | None = None,
    user_id: UUID | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    _can_view_actor(actor, str(user_id) if user_id else None)
    query = select(AuditLog)
    if normalize_role(actor.role) not in manager_roles:
        query = query.where(AuditLog.actor_employee_id == actor.id)
    elif user_id:
        query = query.where(AuditLog.actor_employee_id == str(user_id))
    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    if from_date:
        query = query.where(AuditLog.created_at >= datetime.combine(from_date, time.min, timezone.utc))
    if to_date:
        query = query.where(AuditLog.created_at < datetime.combine(to_date + timedelta(days=1), time.min, timezone.utc))
    rows = db.execute(
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).offset(offset).limit(limit)
    ).scalars().all()
    return {"audit_logs": [_out(row) for row in rows], "limit": limit, "offset": offset}


@router.get("/user/{user_id}")
def logs_for_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    _can_view_actor(actor, str(user_id))
    rows = db.execute(
        select(AuditLog)
        .where(AuditLog.actor_employee_id == str(user_id))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .offset(offset)
        .limit(limit)
    ).scalars().all()
    return {"audit_logs": [_out(row) for row in rows]}


@router.get("/entity/{entity_type}/{entity_id}")
def logs_for_entity(
    entity_type: str,
    entity_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    limit: int = Query(default=100, ge=1, le=500),
):
    _can_view_actor(actor)
    rows = db.execute(
        select(AuditLog)
        .where(AuditLog.entity_type == entity_type, AuditLog.entity_id == str(entity_id))
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
    ).scalars().all()
    return {"audit_logs": [_out(row) for row in rows]}


@router.get("/{log_id}")
def get_audit_log(
    log_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    row = db.get(AuditLog, str(log_id))
    if row is None:
        raise HTTPException(status_code=404, detail="Audit log not found.")
    _can_view_actor(actor, row.actor_employee_id)
    return {"audit_log": _out(row)}
