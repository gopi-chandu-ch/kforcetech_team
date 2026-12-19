from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_SUPER_ADMIN, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.dependencies.authorization import require_roles
from app.models.entities import Approval, Candidate, Employee
from app.schemas.workflow import ReviewDecision
from app.services.workflow import (
    APPROVAL_LABELS,
    add_history,
    add_notification,
    approval_dict,
    candidate_context,
    log_workflow_action,
    notify_reviewers,
    utcnow,
)
from app.services.event_bus import live_events

router = APIRouter(prefix="/api/v1/approvals", tags=["approvals"])
reviewer_roles = [ROLE_MANAGER, ROLE_SUPER_ADMIN]


def _record_decision(approval_id: UUID, decision: str, payload: ReviewDecision, actor: Employee, db: Session):
    if decision in {"rejected", "changes_requested"} and not (payload.comments or "").strip():
        raise HTTPException(
            status_code=422,
            detail="Reviewer comments are required for rejection or change requests.",
        )
    with db.begin_nested():
        approval = db.execute(
            select(Approval).where(Approval.id == str(approval_id)).with_for_update()
        ).scalar_one_or_none()
        if approval is None:
            raise HTTPException(status_code=404, detail="Approval not found.")
        if approval.status != "pending":
            raise HTTPException(status_code=409, detail="This approval has already been decided.")

        candidate = db.execute(
            select(Candidate).where(Candidate.id == approval.candidate_id).with_for_update()
        ).scalar_one()
        now = utcnow()
        approval.status = decision
        approval.reviewer_employee_id = actor.id
        approval.comments = payload.comments
        approval.decision_notes = payload.comments
        approval.decided_at = now
        approval.updated_at = now
        candidate.stage = {
            "approved": "selected",
            "rejected": "rejected",
            "changes_requested": "review",
        }[decision]
        candidate.updated_at = now
        db.add_all([approval, candidate])
        db.flush()

        label = APPROVAL_LABELS[decision]
        add_history(
            db,
            approval=approval,
            candidate=candidate,
            decision=label,
            reviewer=actor,
            comments=payload.comments,
        )
        recipient_id = approval.requested_by_employee_id or candidate.submitted_by_employee_id
        if recipient_id:
            client = candidate_context(candidate)[1]
            add_notification(
                db,
                recipient_id=recipient_id,
                title=f"Candidate {label}",
                message=f"{actor.full_name} marked {candidate.first_name} {candidate.last_name} as {label}."
                + (f" {client}" if client and decision == "approved" else ""),
                candidate_id=candidate.id,
                actor_id=actor.id,
                notification_type={
                    "approved": "approval",
                    "rejected": "rejection",
                    "changes_requested": "changes_requested",
                }[decision],
            )
        log_workflow_action(
            db,
            actor_id=actor.id,
            action=f"candidate_{decision}",
            entity_type="approval",
            entity_id=approval.id,
            metadata={"candidate_id": candidate.id, "comments": payload.comments},
        )
    db.commit()
    live_events.publish("approvals")
    live_events.publish("candidates")
    live_events.publish("notifications")
    return approval_dict(approval)


@router.post("/submit/{candidate_id}", status_code=status.HTTP_201_CREATED)
def submit_candidate(
    candidate_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    with db.begin_nested():
        candidate = db.execute(
            select(Candidate).where(Candidate.id == str(candidate_id)).with_for_update()
        ).scalar_one_or_none()
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")
        is_resubmission = db.execute(
            select(Approval.id).where(Approval.candidate_id == candidate.id).limit(1)
        ).first() is not None
        pending = db.execute(
            select(Approval).where(
                Approval.candidate_id == candidate.id,
                Approval.status == "pending",
            )
        ).scalar_one_or_none()
        if pending:
            raise HTTPException(status_code=409, detail="Candidate already has a pending approval.")
        if candidate.submitted_by_employee_id is None:
            candidate.submitted_by_employee_id = actor.id
        candidate.metadata_ = {**(candidate.metadata_ or {}), "is_draft": False}
        approval = Approval(
            id=str(uuid4()),
            candidate_id=candidate.id,
            requested_by_employee_id=candidate.submitted_by_employee_id or actor.id,
            status="pending",
            created_at=utcnow(),
            updated_at=utcnow(),
        )
        candidate.stage = "review"
        candidate.updated_at = utcnow()
        db.add_all([candidate, approval])
        db.flush()
        add_history(
            db,
            approval=approval,
            candidate=candidate,
            decision=APPROVAL_LABELS["pending"],
            reviewer=None,
            comments=None,
        )
        submitter = db.get(Employee, str(approval.requested_by_employee_id)) or actor
        notify_reviewers(
            db,
            candidate=candidate,
            submitter=submitter,
            is_resubmission=is_resubmission,
        )
        log_workflow_action(
            db,
            actor_id=actor.id,
            action="candidate_submitted_for_approval",
            entity_type="approval",
            entity_id=approval.id,
            metadata={"candidate_id": candidate.id},
        )
    db.commit()
    live_events.publish("approvals")
    live_events.publish("candidates")
    live_events.publish("notifications")
    return approval_dict(approval)


@router.get("/pending", dependencies=[Depends(require_roles(*reviewer_roles))])
def pending_approvals(
    db: Session = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    rows = db.execute(
        select(Approval)
        .where(Approval.status == "pending")
        .order_by(Approval.created_at.asc(), Approval.id)
        .offset(offset)
        .limit(limit)
    ).scalars().all()
    return {"approvals": [approval_dict(row) for row in rows], "limit": limit, "offset": offset}


@router.get("/{approval_id}")
def get_approval(
    approval_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    approval = db.execute(select(Approval).where(Approval.id == str(approval_id))).scalar_one_or_none()
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval not found.")
    if (
        normalize_role(actor.role) not in reviewer_roles
        and approval.requested_by_employee_id != actor.id
    ):
        raise HTTPException(status_code=403, detail="Insufficient permissions.")
    return {"approval": approval_dict(approval)}


@router.post("/{approval_id}/approve", dependencies=[Depends(require_roles(*reviewer_roles))])
def approve(
    approval_id: UUID,
    payload: ReviewDecision | None = None,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    return {"approval": _record_decision(approval_id, "approved", payload or ReviewDecision(), actor, db)}


@router.post("/{approval_id}/reject", dependencies=[Depends(require_roles(*reviewer_roles))])
def reject(
    approval_id: UUID,
    payload: ReviewDecision | None = None,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    return {"approval": _record_decision(approval_id, "rejected", payload or ReviewDecision(), actor, db)}


@router.post("/{approval_id}/request-changes", dependencies=[Depends(require_roles(*reviewer_roles))])
def request_changes(
    approval_id: UUID,
    payload: ReviewDecision | None = None,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    return {"approval": _record_decision(approval_id, "changes_requested", payload or ReviewDecision(), actor, db)}
