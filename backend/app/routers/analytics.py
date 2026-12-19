from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_SUPER_ADMIN
from app.database.session import get_db
from app.dependencies.authorization import require_roles
from app.models.entities import Approval, ApprovalHistory, Candidate, Employee
from app.services.workflow import APPROVAL_LABELS, latest_approvals_query, recruiter_metrics

router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["analytics"],
    dependencies=[Depends(require_roles(ROLE_MANAGER, ROLE_SUPER_ADMIN))],
)


@router.get("/recruitment-funnel")
def recruitment_funnel(db: Session = Depends(get_db)):
    rows = db.execute(
        select(Candidate.stage, func.count(Candidate.id))
        .group_by(Candidate.stage)
        .order_by(Candidate.stage)
    )
    return {"funnel": [{"stage": stage, "count": count} for stage, count in rows]}


@router.get("/candidate-status")
def candidate_status(db: Session = Depends(get_db)):
    latest = latest_approvals_query()
    rows = db.execute(
        select(latest.c.status, func.count())
        .group_by(latest.c.status)
        .order_by(latest.c.status)
    )
    counts = {APPROVAL_LABELS.get(state, state): count for state, count in rows}
    no_approval = db.execute(
        select(func.count(Candidate.id)).where(
            ~Candidate.id.in_(select(Approval.candidate_id))
        )
    ).scalar_one()
    counts["Not Submitted"] = int(no_approval)
    return {"statuses": [{"status": label, "count": count} for label, count in counts.items()]}


@router.get("/candidate-sources")
def candidate_sources(db: Session = Depends(get_db)):
    rows = db.execute(
        select(func.coalesce(Candidate.source, "Unknown"), func.count(Candidate.id))
        .group_by(func.coalesce(Candidate.source, "Unknown"))
        .order_by(func.count(Candidate.id).desc())
    )
    return {"sources": [{"source": source, "count": count} for source, count in rows]}


@router.get("/monthly-trends")
def monthly_trends(db: Session = Depends(get_db)):
    month = func.to_char(func.date_trunc("month", Candidate.created_at), "YYYY-MM")
    rows = db.execute(
        select(month.label("month"), func.count(Candidate.id))
        .group_by(month)
        .order_by(month)
    )
    return {"trends": [{"month": month_value, "candidate_submissions": count} for month_value, count in rows]}


@router.get("/recruiter-performance")
def recruiter_performance(db: Session = Depends(get_db)):
    employees = db.execute(
        select(Employee).where(func.lower(Employee.role) == "recruiter").order_by(Employee.full_name)
    ).scalars().all()
    return {"recruiters": [{**recruiter_metrics(db, employee.id), "recruiter_name": employee.full_name, "email": employee.email} for employee in employees]}


@router.get("/approval-statistics")
def approval_statistics(db: Session = Depends(get_db)):
    latest = latest_approvals_query()
    current = db.execute(
        select(latest.c.status, func.count())
        .group_by(latest.c.status)
    )
    historical = db.execute(
        select(ApprovalHistory.decision, func.count(ApprovalHistory.id))
        .group_by(ApprovalHistory.decision)
    )
    return {
        "current": [{"status": APPROVAL_LABELS.get(value, value), "count": count} for value, count in current],
        "history": [{"decision": decision, "count": count} for decision, count in historical],
    }
