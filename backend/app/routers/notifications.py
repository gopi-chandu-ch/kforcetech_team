from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Employee, Notification
from app.services.workflow import log_workflow_action, notification_dict, utcnow

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    unread_only: bool = False,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    query = select(Notification).where(Notification.recipient_employee_id == actor.id)
    if unread_only:
        query = query.where(Notification.is_read.is_(False), Notification.read_at.is_(None))
    rows = db.execute(
        query.order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset(offset)
        .limit(limit)
    ).scalars().all()
    return {"notifications": [notification_dict(row) for row in rows], "limit": limit, "offset": offset}


@router.get("/unread-count")
def unread_count(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    count = db.execute(
        select(Notification.id).where(
            Notification.recipient_employee_id == actor.id,
            Notification.is_read.is_(False),
            Notification.read_at.is_(None),
        )
    ).scalars().all()
    return {"unread_count": len(count)}


@router.patch("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    now = utcnow()
    db.execute(
        update(Notification)
        .where(
            Notification.recipient_employee_id == actor.id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True, read_at=now)
    )
    log_workflow_action(
        db,
        actor_id=actor.id,
        action="notifications_marked_read",
        entity_type="notification",
        entity_id=actor.id,
    )
    return {"message": "Notifications marked as read."}


@router.patch("/{notification_id}/read")
def mark_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    row = db.execute(
        select(Notification).where(
            Notification.id == str(notification_id),
            Notification.recipient_employee_id == actor.id,
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    row.is_read = True
    row.read_at = row.read_at or utcnow()
    db.add(row)
    log_workflow_action(
        db,
        actor_id=actor.id,
        action="notification_marked_read",
        entity_type="notification",
        entity_id=row.id,
    )
    return {"notification": notification_dict(row)}


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notification(
    notification_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    row = db.execute(
        select(Notification).where(
            Notification.id == str(notification_id),
            Notification.recipient_employee_id == actor.id,
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    db.delete(row)
    log_workflow_action(
        db,
        actor_id=actor.id,
        action="notification_deleted",
        entity_type="notification",
        entity_id=row.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
