from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import Text, and_, func, or_, select, true, cast
from sqlalchemy.orm import Session

from app.core.permissions import (
    ROLE_MANAGER,
    ROLE_RECRUITER,
    ROLE_SUPER_ADMIN,
    normalize_role,
)
from app.models.entities import (
    Approval,
    Candidate,
    CandidateActivity,
    CandidateDocument,
    Employee,
)
from app.services.workflow import add_assignment_notification


APPROVAL_LABELS = {
    "pending": "Pending Approval",
    "approved": "Approved",
    "rejected": "Rejected",
    "changes_requested": "Changes Requested",
}
APPROVAL_STATUSES = {value: key for key, value in APPROVAL_LABELS.items()}


def candidate_visibility(actor: Employee):
    role = normalize_role(actor.role)
    if role == ROLE_SUPER_ADMIN:
        return true()
    if role == ROLE_RECRUITER:
        return or_(
            Candidate.recruiter_id == actor.id,
            and_(
                Candidate.recruiter_id.is_(None),
                Candidate.submitted_by_employee_id == actor.id,
            ),
        )
    if role == ROLE_MANAGER:
        team_ids = select(Employee.id).where(
            Employee.is_active.is_(True),
            or_(
                Employee.metadata_["manager_id"].astext == str(actor.id),
                Employee.metadata_["assigned_manager_id"].astext == str(actor.id),
                Employee.metadata_["managerId"].astext == str(actor.id),
                Employee.metadata_["assignedManagerId"].astext == str(actor.id),
            ),
        )
        return or_(
            Candidate.recruiter_id == actor.id,
            Candidate.submitted_by_employee_id == actor.id,
            Candidate.recruiter_id.in_(team_ids),
            Candidate.submitted_by_employee_id.in_(team_ids),
            Candidate.metadata_["permitted_employee_ids"].contains([str(actor.id)]),
        )
    raise HTTPException(status_code=403, detail="Insufficient permissions.")


def record_candidate_activity(
    db: Session,
    *,
    candidate_id: str,
    actor_id: str | None,
    action: str,
    details: dict[str, Any] | None = None,
) -> CandidateActivity:
    activity = CandidateActivity(
        id=str(uuid4()),
        candidate_id=candidate_id,
        actor_employee_id=actor_id,
        action=action,
        details=details or {},
        created_at=datetime.now(timezone.utc),
    )
    db.add(activity)
    db.flush()
    return activity


class CandidateManagementService:
    def get_visible_candidate(
        self, db: Session, candidate_id: str, actor: Employee
    ) -> Candidate:
        candidate = db.execute(
            select(Candidate).where(
                Candidate.id == candidate_id,
                Candidate.archived_at.is_(None),
                candidate_visibility(actor),
            )
        ).scalar_one_or_none()
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")
        return candidate

    def list_candidates(
        self,
        db: Session,
        actor: Employee,
        *,
        query: str | None,
        stage: str | None,
        target_client: str | None,
        h1b_status: str | None = None,
        stamping_status: str | None = None,
        skill: str | None = None,
        min_experience: float | None = None,
        location: str | None = None,
        recruiter_id: str | None,
        approval_status: str | None,
        sort_by: str,
        sort_order: str,
        page: int,
        page_size: int,
        my_candidates: bool = False,
    ) -> tuple[list[Candidate], int]:
        statement = select(Candidate).where(
            Candidate.archived_at.is_(None),
            candidate_visibility(actor),
        )

        if my_candidates:
            statement = statement.where(
                or_(
                    Candidate.recruiter_id == actor.id,
                    and_(
                        Candidate.recruiter_id.is_(None),
                        Candidate.submitted_by_employee_id == actor.id,
                    ),
                )
            )
        if query:
            pattern = f"%{query.strip()}%"
            statement = statement.where(
                or_(
                    Candidate.first_name.ilike(pattern),
                    Candidate.last_name.ilike(pattern),
                    (Candidate.first_name + " " + Candidate.last_name).ilike(pattern),
                    Candidate.email.ilike(pattern),
                    Candidate.phone.ilike(pattern),
                    Candidate.designation.ilike(pattern),
                    Candidate.current_employer.ilike(pattern),
                    Candidate.current_location.ilike(pattern),
                    Candidate.target_client.ilike(pattern),
                    cast(Candidate.primary_skills, Text).ilike(pattern),
                    cast(Candidate.secondary_skills, Text).ilike(pattern),
                )
            )
        if stage:
            statement = statement.where(Candidate.stage == stage)
        if target_client:
            statement = statement.where(Candidate.target_client.ilike(f"%{target_client.strip()}%"))
        if h1b_status:
            statement = statement.where(Candidate.h1b_status.ilike(f"%{h1b_status.strip()}%"))
        if stamping_status:
            statement = statement.where(Candidate.stamping_status.ilike(f"%{stamping_status.strip()}%"))
        if skill:
            skill_pattern = f"%{skill.strip()}%"
            statement = statement.where(
                or_(
                    cast(Candidate.primary_skills, Text).ilike(skill_pattern),
                    cast(Candidate.secondary_skills, Text).ilike(skill_pattern),
                )
            )
        if min_experience is not None:
            statement = statement.where(Candidate.total_experience_years >= min_experience)
        if location:
            statement = statement.where(Candidate.current_location.ilike(f"%{location.strip()}%"))
        if recruiter_id:
            statement = statement.where(Candidate.recruiter_id == recruiter_id)
        if approval_status:
            approval_key = APPROVAL_STATUSES[approval_status]
            latest = (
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
            statement = statement.outerjoin(
                latest,
                and_(
                    latest.c.candidate_id == Candidate.id,
                    latest.c.row_number == 1,
                ),
            )
            if approval_key == "pending":
                statement = statement.where(latest.c.status == approval_key)
            else:
                statement = statement.where(latest.c.status == approval_key)

        total = db.execute(
            select(func.count()).select_from(statement.order_by(None).subquery())
        ).scalar_one()
        order_columns = {
            "created_at": Candidate.created_at,
            "updated_at": Candidate.updated_at,
            "full_name": func.lower(Candidate.first_name + " " + Candidate.last_name),
            "email": func.lower(Candidate.email),
            "stage": Candidate.stage,
            "submission_date": Candidate.submission_date,
        }
        order_column = order_columns[sort_by]
        statement = statement.order_by(
            order_column.desc() if sort_order == "desc" else order_column.asc(),
            Candidate.id.asc(),
        )
        rows = db.execute(
            statement.offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()
        return rows, total

    def create_candidate(
        self, db: Session, actor: Employee, values: dict[str, Any]
    ) -> Candidate:
        first_name, last_name = self._split_name(values.pop("full_name"))
        requested_recruiter = values.pop("recruiter_id", None)
        is_draft = values.pop("is_draft", False)
        role = normalize_role(actor.role)
        if role == ROLE_RECRUITER:
            recruiter_id = actor.id
        else:
            recruiter_id = str(requested_recruiter) if requested_recruiter else None
            if recruiter_id:
                self.validate_recruiter_assignment(db, actor, recruiter_id)
        target_role = values.pop("target_role", None)
        candidate = Candidate(
            id=str(uuid4()),
            first_name=first_name,
            last_name=last_name,
            email=values.pop("email"),
            position=target_role or values.get("designation") or "Candidate",
            target_role=target_role,
            stage=values.pop("stage", "new"),
            source=values.pop("source", None),
            submitted_by_employee_id=actor.id,
            recruiter_id=recruiter_id,
            submission_date=values.pop(
                "submission_date", datetime.now(timezone.utc)
            ),
            metadata_={"is_draft": is_draft},
            **values,
        )
        db.add(candidate)
        db.flush()
        record_candidate_activity(
            db, candidate_id=candidate.id, actor_id=actor.id, action="created"
        )
        if recruiter_id and recruiter_id != actor.id:
            add_assignment_notification(
                db,
                recipient_id=recruiter_id,
                candidate_id=candidate.id,
                message=f"{actor.full_name} assigned {candidate.full_name} to you.",
                actor_id=actor.id,
            )
        return candidate

    def update_candidate(
        self, db: Session, actor: Employee, candidate: Candidate, values: dict[str, Any]
    ) -> Candidate:
        if "full_name" in values:
            candidate.first_name, candidate.last_name = self._split_name(
                values.pop("full_name")
            )
        if "email" in values:
            candidate.email = values.pop("email")
        for field, value in values.items():
            if field == "target_role":
                candidate.target_role = value
                candidate.position = value or "Candidate"
            elif hasattr(candidate, field):
                setattr(candidate, field, value)
        candidate.updated_at = datetime.now(timezone.utc)
        db.add(candidate)
        record_candidate_activity(
            db,
            candidate_id=candidate.id,
            actor_id=actor.id,
            action="updated",
            details={"fields": sorted(values.keys())},
        )
        db.flush()
        return candidate

    def assign_candidate(
        self,
        db: Session,
        actor: Employee,
        candidate: Candidate,
        recruiter_id: str | None,
    ) -> Candidate:
        role = normalize_role(actor.role)
        if role not in {ROLE_SUPER_ADMIN, ROLE_MANAGER}:
            raise HTTPException(status_code=403, detail="Insufficient permissions.")
        if recruiter_id:
            self.validate_recruiter_assignment(db, actor, recruiter_id)
        previous_recruiter_id = candidate.recruiter_id
        candidate.recruiter_id = recruiter_id
        candidate.updated_at = datetime.now(timezone.utc)
        db.add(candidate)
        record_candidate_activity(
            db,
            candidate_id=candidate.id,
            actor_id=actor.id,
            action="assigned",
            details={"recruiter_id": recruiter_id},
        )
        if recruiter_id and recruiter_id != previous_recruiter_id:
            add_assignment_notification(
                db,
                recipient_id=recruiter_id,
                candidate_id=candidate.id,
                message=f"{actor.full_name} assigned {candidate.full_name} to you.",
                actor_id=actor.id,
            )
        db.flush()
        return candidate

    def validate_recruiter_assignment(
        self, db: Session, actor: Employee, recruiter_id: str
    ) -> Employee:
        recruiter = db.get(Employee, recruiter_id)
        if recruiter is None or not recruiter.is_active or normalize_role(recruiter.role) != ROLE_RECRUITER:
            raise HTTPException(status_code=400, detail="An active recruiter is required.")
        if normalize_role(actor.role) == ROLE_MANAGER:
            assigned_manager = (
                recruiter.metadata_.get("manager_id")
                or recruiter.metadata_.get("assigned_manager_id")
                or recruiter.metadata_.get("managerId")
                or recruiter.metadata_.get("assignedManagerId")
            )
            if assigned_manager != actor.id:
                raise HTTPException(
                    status_code=403,
                    detail="Managers may assign candidates only to their team.",
                )
        return recruiter

    def archive_candidate(
        self, db: Session, actor: Employee, candidate: Candidate
    ) -> None:
        candidate.archived_at = datetime.now(timezone.utc)
        candidate.updated_at = candidate.archived_at
        db.add(candidate)
        record_candidate_activity(
            db, candidate_id=candidate.id, actor_id=actor.id, action="archived"
        )
        db.flush()

    def serialize_candidate(self, db: Session, candidate: Candidate) -> dict[str, Any]:
        approval = db.execute(
            select(Approval)
            .where(Approval.candidate_id == candidate.id)
            .order_by(Approval.created_at.desc(), Approval.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        recruiter_id = candidate.recruiter_id
        recruiter = db.get(Employee, recruiter_id) if recruiter_id else None
        reviewer = (
            db.get(Employee, approval.reviewer_employee_id)
            if approval and approval.reviewer_employee_id
            else None
        )
        resume = db.execute(
            select(CandidateDocument)
            .where(CandidateDocument.candidate_id == candidate.id)
            .order_by(CandidateDocument.created_at.desc(), CandidateDocument.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        return {
            "id": candidate.id,
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "current_location": candidate.current_location,
            "current_employer": candidate.current_employer,
            "designation": candidate.designation or candidate.position,
            "total_experience_years": candidate.total_experience_years,
            "us_it_experience_years": candidate.us_it_experience_years,
            "notice_period_days": candidate.notice_period_days,
            "primary_skills": candidate.primary_skills or [],
            "secondary_skills": candidate.secondary_skills or [],
            "certifications": candidate.certifications or [],
            "work_auth_type": candidate.work_auth_type,
            "h1b_status": candidate.h1b_status,
            "stamping_status": candidate.stamping_status,
            "h1b_validity_date": candidate.h1b_validity_date,
            "stamping_consular_post": candidate.stamping_consular_post,
            "i94_validity_date": candidate.i94_validity_date,
            "open_to_relocate": candidate.open_to_relocate,
            "linked_in_url": candidate.linked_in_url,
            "is_profile_verified": candidate.is_profile_verified,
            "target_client": candidate.target_client,
            "requisition_id": candidate.requisition_id,
            "target_role": candidate.target_role or candidate.position,
            "expected_rate_usd_per_hour": candidate.expected_rate_usd_per_hour,
            "recruiter_id": candidate.recruiter_id,
            "recruiter_name": recruiter.full_name if recruiter else None,
            "recruiter_comments": candidate.recruiter_comments,
            "submission_date": candidate.submission_date,
            "approval_status": (
                APPROVAL_LABELS[approval.status]
                if approval
                else "Draft"
            ),
            "reviewed_by": (
                reviewer.full_name if reviewer else None
            ),
            "review_date": approval.decided_at if approval else None,
            "reviewer_comments": approval.comments if approval else None,
            "resume_id": resume.id if resume else None,
            "resume_file_name": resume.original_name if resume else candidate.resume_filename,
            "resume_file_size": (
                f"{resume.size_bytes} bytes" if resume else None
            ),
            "resume_version": resume.version if resume else candidate.resume_version,
            "stage": candidate.stage,
            "source": candidate.source,
            "archived_at": candidate.archived_at,
            "created_at": candidate.created_at,
            "updated_at": candidate.updated_at,
        }

    @staticmethod
    def _split_name(full_name: str) -> tuple[str, str]:
        parts = full_name.strip().split(maxsplit=1)
        return parts[0], parts[1] if len(parts) > 1 else ""


candidate_management = CandidateManagementService()
