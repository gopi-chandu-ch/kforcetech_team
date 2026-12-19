from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.permissions import (
    ROLE_ADMIN,
    ROLE_RECRUITER,
    normalize_role,
)
from app.models.entities import (
    Approval,
    ApprovalHistory,
    AuditLog,
    Candidate,
    Employee,
    Notification,
)

APPROVAL_LABELS = {
    "pending": "Pending Approval",
    "approved": "Approved",
    "rejected": "Rejected",
    "changes_requested": "Changes Requested",
}


def display_role(role: str | None) -> str | None:
    if not role:
        return None
    normalized = normalize_role(role)
    return {
        ROLE_ADMIN: "Admin",
        ROLE_RECRUITER: "Recruiter",
    }.get(normalized, role)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def latest_approvals_query():
    ranked = (
        select(
            Approval.candidate_id.label("candidate_id"),
            Approval.status.label("status"),
            func.row_number()
            .over(
                partition_by=Approval.candidate_id,
                order_by=(Approval.created_at.desc(), Approval.id.desc()),
            )
            .label("row_number"),
        )
        .subquery()
    )
    return select(ranked.c.candidate_id, ranked.c.status).where(ranked.c.row_number == 1).subquery()


def candidate_context(candidate: Candidate) -> tuple[str | None, str | None]:
    metadata = candidate.metadata_ or {}
    requisition_id = metadata.get("requisition_id") or metadata.get("requisitionId") or metadata.get("requisition")
    target_client = metadata.get("target_client") or metadata.get("targetClient") or metadata.get("client")
    return (
        str(requisition_id) if requisition_id is not None else None,
        str(target_client) if target_client is not None else None,
    )


def approval_dict(row: Approval) -> dict[str, Any]:
    candidate = row.candidate
    recruiter_id = row.requested_by_employee_id or candidate.submitted_by_employee_id
    return {
        "id": row.id,
        "candidate_id": row.candidate_id,
        "candidate_name": f"{candidate.first_name} {candidate.last_name}",
        "candidate_email": candidate.email,
        "position": candidate.position,
        "recruiter_id": recruiter_id,
        "reviewer_id": row.reviewer_employee_id,
        "decision": APPROVAL_LABELS[row.status],
        "status": APPROVAL_LABELS[row.status],
        "comments": row.comments,
        "reviewer_comments": row.comments,
        "submitted_at": row.created_at,
        "reviewed_at": row.decided_at,
        "requisition_id": candidate_context(candidate)[0],
        "target_client": candidate_context(candidate)[1],
    }


def history_dict(row: ApprovalHistory) -> dict[str, Any]:
    candidate = row.candidate
    recruiter = row.recruiter
    reviewer = row.reviewer
    return {
        "id": row.id,
        "approval_id": row.approval_id,
        "candidate_id": row.candidate_id,
        "candidate_name": f"{candidate.first_name} {candidate.last_name}" if candidate else None,
        "recruiter_id": row.recruiter_id,
        "recruiter_name": recruiter.full_name if recruiter else None,
        "reviewer_id": row.reviewer_id,
        "reviewer_name": reviewer.full_name if reviewer else None,
        "decision": row.decision,
        "reviewer_role": row.reviewer_role,
        "comments": row.comments,
        "timestamp": row.decided_at,
        "requisition_id": row.requisition_id,
        "target_client": row.target_client,
    }


def add_history(
    db: Session,
    *,
    approval: Approval,
    candidate: Candidate,
    decision: str,
    reviewer: Employee | None,
    comments: str | None,
) -> ApprovalHistory:
    requisition_id, target_client = candidate_context(candidate)
    row = ApprovalHistory(
        id=str(uuid4()),
        approval_id=approval.id,
        candidate_id=candidate.id,
        recruiter_id=approval.requested_by_employee_id or candidate.submitted_by_employee_id,
        reviewer_id=reviewer.id if reviewer else None,
        decision=decision,
        reviewer_role=display_role(reviewer.role) if reviewer else None,
        comments=comments,
        decided_at=utcnow(),
        requisition_id=requisition_id,
        target_client=target_client,
    )
    db.add(row)
    db.flush()
    return row


def add_notification(
    db: Session,
    *,
    recipient_id: str,
    title: str,
    message: str,
    candidate_id: str | None = None,
    actor_id: str | None = None,
    notification_type: str = "system",
) -> Notification:
    row = Notification(
        id=str(uuid4()),
        recipient_employee_id=recipient_id,
        candidate_id=candidate_id,
        actor_employee_id=actor_id,
        title=title,
        body=message,
        notification_type=notification_type,
        read_at=None,
        is_read=False,
        created_at=utcnow(),
    )
    db.add(row)
    db.flush()
    return row


def notify_reviewers(
    db: Session,
    *,
    candidate: Candidate,
    submitter: Employee,
    is_resubmission: bool = False,
) -> None:
    reviewers = db.execute(
        select(Employee).where(
            Employee.is_active.is_(True),
            func.lower(Employee.role).in_(("super_admin", "admin", "super admin", "manager", "hiring manager", "hr admin")),
        )
    ).scalars()
    client = candidate_context(candidate)[1]
    for reviewer in reviewers:
        add_notification(
            db,
            recipient_id=reviewer.id,
            title="Candidate Resubmitted" if is_resubmission else "New Candidate Submission",
            message=f"{submitter.full_name} {'resubmitted' if is_resubmission else 'submitted'} "
            f"{candidate.first_name} {candidate.last_name}"
            + (f" for {client}." if client else "."),
            candidate_id=candidate.id,
            actor_id=submitter.id,
            notification_type="resubmission",
        )


def add_assignment_notification(
    db: Session,
    *,
    recipient_id: str,
    candidate_id: str | None,
    message: str,
    actor_id: str | None = None,
) -> Notification:
    return add_notification(
        db,
        recipient_id=recipient_id,
        title="Candidate Assignment",
        message=message,
        candidate_id=candidate_id,
        actor_id=actor_id,
        notification_type="assignment",
    )


def log_workflow_action(
    db: Session,
    *,
    actor_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    row = AuditLog(
        id=str(uuid4()),
        actor_employee_id=actor_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_=metadata or {},
        created_at=utcnow(),
    )
    db.add(row)
    db.flush()
    return row


def notification_dict(row: Notification) -> dict[str, Any]:
    return {
        "id": row.id,
        "title": row.title,
        "message": row.body,
        "body": row.body,
        "type": getattr(row, "notification_type", None) or "system",
        "is_read": row.is_read or row.read_at is not None,
        "read_at": row.read_at,
        "candidate_id": row.candidate_id,
        "candidate_name": (
            f"{row.candidate.first_name} {row.candidate.last_name}"
            if row.candidate is not None
            else None
        ),
        "actor_name": row.actor.full_name if row.actor is not None else None,
        "timestamp": row.created_at,
        "created_at": row.created_at,
    }


def recruiter_metrics(db: Session, employee_id: str) -> dict[str, Any]:
    latest = latest_approvals_query()
    counts = db.execute(
        select(
            func.count(Candidate.id),
            func.coalesce(func.sum(case((latest.c.status == "pending", 1), else_=0)), 0),
            func.coalesce(func.sum(case((latest.c.status == "approved", 1), else_=0)), 0),
            func.coalesce(func.sum(case((latest.c.status == "rejected", 1), else_=0)), 0),
            func.coalesce(func.sum(case((latest.c.status == "changes_requested", 1), else_=0)), 0),
            func.max(Candidate.created_at),
        )
        .select_from(Candidate)
        .outerjoin(latest, latest.c.candidate_id == Candidate.id)
        .where(Candidate.submitted_by_employee_id == employee_id)
    ).one()
    total, pending, approved, rejected, changes, last_submission = counts
    last_decision = db.execute(
        select(func.max(ApprovalHistory.decided_at)).where(ApprovalHistory.recruiter_id == employee_id)
    ).scalar_one()
    decided = approved + rejected + changes
    return {
        "recruiter_id": employee_id,
        "total_submissions": int(total or 0),
        "pending_approvals": int(pending or 0),
        "approved_count": int(approved or 0),
        "rejected_count": int(rejected or 0),
        "changes_requested_count": int(changes or 0),
        "last_activity": max(
            (value for value in (last_submission, last_decision) if value is not None),
            default=None,
        ),
        "approval_percentage": round((approved / decided) * 100, 2) if decided else 0.0,
    }
