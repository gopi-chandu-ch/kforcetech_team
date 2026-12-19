from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_RECRUITER, ROLE_SUPER_ADMIN, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import ApprovalHistory, Candidate, Employee
from app.services.workflow import APPROVAL_LABELS, latest_approvals_query, recruiter_metrics

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])
manager_roles = {ROLE_MANAGER, ROLE_SUPER_ADMIN}


def _check_report_access(actor: Employee) -> None:
    if normalize_role(actor.role) not in {ROLE_RECRUITER, *manager_roles}:
        raise HTTPException(status_code=403, detail="Insufficient permissions.")


def _candidate_query(
    actor: Employee,
    *,
    q: str | None,
    stage: str | None,
    source: str | None,
    recruiter_id: str | None,
    from_date: date | None,
    to_date: date | None,
):
    query = select(Candidate)
    if normalize_role(actor.role) == ROLE_RECRUITER:
        query = query.where(Candidate.submitted_by_employee_id == actor.id)
    elif recruiter_id:
        query = query.where(Candidate.submitted_by_employee_id == recruiter_id)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.where(
            Candidate.first_name.ilike(pattern)
            | Candidate.last_name.ilike(pattern)
            | Candidate.email.ilike(pattern)
            | Candidate.position.ilike(pattern)
        )
    if stage:
        query = query.where(Candidate.stage == stage)
    if source:
        query = query.where(Candidate.source.ilike(f"%{source}%"))
    if from_date:
        query = query.where(Candidate.created_at >= datetime.combine(from_date, time.min, timezone.utc))
    if to_date:
        query = query.where(Candidate.created_at < datetime.combine(to_date + timedelta(days=1), time.min, timezone.utc))
    return query.order_by(Candidate.created_at.desc(), Candidate.id)


def _candidate_out(candidate: Candidate):
    return {
        "id": candidate.id,
        "first_name": candidate.first_name,
        "last_name": candidate.last_name,
        "full_name": f"{candidate.first_name} {candidate.last_name}",
        "email": candidate.email,
        "phone": candidate.phone,
        "position": candidate.position,
        "stage": candidate.stage,
        "source": candidate.source,
        "recruiter_id": candidate.submitted_by_employee_id,
        "metadata": candidate.metadata_ or {},
        "created_at": candidate.created_at,
        "updated_at": candidate.updated_at,
    }


@router.get("/candidates")
def candidate_report(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    q: str | None = Query(default=None, max_length=120),
    stage: str | None = None,
    source: str | None = Query(default=None, max_length=160),
    recruiter_id: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
):
    _check_report_access(actor)
    query = _candidate_query(
        actor,
        q=q,
        stage=stage,
        source=source,
        recruiter_id=recruiter_id,
        from_date=from_date,
        to_date=to_date,
    )
    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = db.execute(query.offset(offset).limit(limit)).scalars().all()
    return {"candidates": [_candidate_out(row) for row in rows], "total": total, "limit": limit, "offset": offset}


@router.get("/approvals")
def approval_report(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    decision: str | None = None,
    recruiter_id: str | None = None,
    reviewer_id: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=500, ge=1, le=5000),
):
    _check_report_access(actor)
    query = select(ApprovalHistory)
    if normalize_role(actor.role) == ROLE_RECRUITER:
        query = query.where(ApprovalHistory.recruiter_id == actor.id)
    elif recruiter_id:
        query = query.where(ApprovalHistory.recruiter_id == recruiter_id)
    if reviewer_id:
        query = query.where(ApprovalHistory.reviewer_id == reviewer_id)
    if decision:
        query = query.where(ApprovalHistory.decision.ilike(decision))
    if from_date:
        query = query.where(ApprovalHistory.decided_at >= datetime.combine(from_date, time.min, timezone.utc))
    if to_date:
        query = query.where(ApprovalHistory.decided_at < datetime.combine(to_date + timedelta(days=1), time.min, timezone.utc))
    rows = db.execute(query.order_by(ApprovalHistory.decided_at.desc()).limit(limit)).scalars().all()
    from app.services.workflow import history_dict
    return {"approvals": [history_dict(row) for row in rows]}


@router.get("/recruiter-performance")
def recruiter_performance_report(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    _check_report_access(actor)
    if normalize_role(actor.role) == ROLE_RECRUITER:
        employees = [actor]
    else:
        employees = db.execute(
            select(Employee).where(func.lower(Employee.role) == "recruiter").order_by(Employee.full_name)
        ).scalars().all()
    return {
        "recruiters": [
            {
                **recruiter_metrics(db, employee.id),
                "recruiter_name": employee.full_name,
                "recruiter_email": employee.email,
            }
            for employee in employees
        ]
    }


@router.get("/recruitment-summary")
def recruitment_summary(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
):
    _check_report_access(actor)
    query = select(Candidate)
    if normalize_role(actor.role) == ROLE_RECRUITER:
        query = query.where(Candidate.submitted_by_employee_id == actor.id)
    candidates = db.execute(query).scalars().all()
    latest = latest_approvals_query()
    status_query = select(latest.c.status, func.count()).select_from(
        latest.join(Candidate, Candidate.id == latest.c.candidate_id)
    )
    if normalize_role(actor.role) == ROLE_RECRUITER:
        status_query = status_query.where(Candidate.submitted_by_employee_id == actor.id)
    status_query = status_query.group_by(latest.c.status)
    return {
        "total_candidates": len(candidates),
        "candidate_stages": {
            stage: sum(candidate.stage == stage for candidate in candidates)
            for stage in sorted({candidate.stage for candidate in candidates})
        },
        "approval_status": [
            {"status": APPROVAL_LABELS.get(state, state), "count": count}
            for state, count in db.execute(status_query)
        ],
    }


@router.get("/export/excel")
def export_candidates_excel(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
    q: str | None = Query(default=None, max_length=120),
    stage: str | None = None,
    source: str | None = Query(default=None, max_length=160),
    recruiter_id: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
):
    _check_report_access(actor)
    query = _candidate_query(
        actor,
        q=q,
        stage=stage,
        source=source,
        recruiter_id=recruiter_id,
        from_date=from_date,
        to_date=to_date,
    )
    candidates = db.execute(query).scalars().all()
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Candidates"
    headers = ("Candidate ID", "First Name", "Last Name", "Email", "Phone", "Position", "Stage", "Source", "Recruiter ID", "Created At")
    sheet.append(headers)
    for candidate in candidates:
        sheet.append(
            (
                candidate.id,
                candidate.first_name,
                candidate.last_name,
                candidate.email,
                candidate.phone,
                candidate.position,
                candidate.stage,
                candidate.source,
                candidate.submitted_by_employee_id,
                candidate.created_at.isoformat() if candidate.created_at else None,
            )
        )
    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="kforcetech-candidates.xlsx"'},
    )
