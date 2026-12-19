from datetime import datetime, timezone
from typing import Any, Optional
from uuid import uuid4
from sqlalchemy.orm import Session

from app.models.entities import AuditLog, Notification


def log_action(
    db: Session,
    *,
    actor_employee_id: Optional[str],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> AuditLog:
    row = AuditLog(
        id=str(uuid4()),
        actor_employee_id=str(actor_employee_id) if actor_employee_id else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else None,
        metadata_=metadata or {},
        ip_address=ip_address,
        user_agent=user_agent,
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.flush()
    return row


def notify(
    db: Session,
    *,
    recipient_employee_id: str,
    title: str,
    body: str,
    candidate_id: Optional[str] = None,
) -> Notification:
    row = Notification(
        id=str(uuid4()),
        recipient_employee_id=str(recipient_employee_id),
        candidate_id=str(candidate_id) if candidate_id else None,
        title=title,
        body=body,
        is_read=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(row)
    db.flush()
    return row
