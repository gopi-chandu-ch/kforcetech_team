from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_MANAGER, ROLE_SUPER_ADMIN, normalize_role
from app.models.entities import (
    Approval,
    ApprovalHistory,
    Candidate,
    CandidateActivity,
    CandidateDocument,
    CandidateDuplicate,
    Employee,
    Interview,
    Notification,
)
from app.services.candidate_management import candidate_visibility, record_candidate_activity


IDENTIFIERS = ("email", "phone", "linked_in_url")


def _normalized_identifier(field: str, value: str | None) -> str | None:
    if not value:
        return None
    normalized = value.strip().lower()
    if field == "phone":
        normalized = "".join(character for character in normalized if character.isdigit())
    elif field == "linked_in_url":
        normalized = normalized.removeprefix("https://").removeprefix("http://")
        normalized = normalized.removeprefix("www.").rstrip("/")
    return normalized or None


class DuplicateService:
    def list_matches(
        self, db: Session, actor: Employee, *, status: str | None, page: int, page_size: int
    ) -> tuple[list[CandidateDuplicate], int]:
        statement = select(CandidateDuplicate).where(
            CandidateDuplicate.primary_candidate_id.in_(
                select(Candidate.id).where(candidate_visibility(actor))
            ),
            CandidateDuplicate.duplicate_candidate_id.in_(
                select(Candidate.id).where(candidate_visibility(actor))
            ),
        )
        if status:
            statement = statement.where(CandidateDuplicate.status == status)
        total = db.execute(
            select(func.count()).select_from(statement.order_by(None).subquery())
        ).scalar_one()
        rows = db.execute(
            statement.order_by(
                CandidateDuplicate.detected_at.desc(), CandidateDuplicate.id
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).scalars().all()
        return rows, total

    def get_visible_match(
        self, db: Session, match_id: str, actor: Employee
    ) -> CandidateDuplicate:
        match = db.get(CandidateDuplicate, match_id)
        if match is None:
            raise HTTPException(status_code=404, detail="Duplicate alert not found.")
        visible_ids = set(
            db.execute(
                select(Candidate.id).where(
                    Candidate.id.in_(
                        [match.primary_candidate_id, match.duplicate_candidate_id]
                    ),
                    candidate_visibility(actor),
                )
            ).scalars()
        )
        if (
            match.primary_candidate_id not in visible_ids
            or match.duplicate_candidate_id not in visible_ids
        ):
            raise HTTPException(status_code=404, detail="Duplicate alert not found.")
        return match

    def scan(self, db: Session, actor: Employee) -> list[CandidateDuplicate]:
        candidates = db.execute(
            select(Candidate)
            .where(
                Candidate.archived_at.is_(None),
                candidate_visibility(actor),
            )
            .order_by(Candidate.created_at, Candidate.id)
        ).scalars().all()
        seen: dict[tuple[str, str], Candidate] = {}
        existing_pairs = {
            (row.primary_candidate_id, row.duplicate_candidate_id, row.duplicate_field)
            for row in db.execute(select(CandidateDuplicate)).scalars()
        }
        added: list[CandidateDuplicate] = []
        for candidate in candidates:
            for field in IDENTIFIERS:
                identifier = _normalized_identifier(field, getattr(candidate, field))
                if not identifier:
                    continue
                previous = seen.get((field, identifier))
                if previous is None:
                    seen[(field, identifier)] = candidate
                    continue
                pair = (previous.id, candidate.id, field)
                if pair in existing_pairs:
                    continue
                match = CandidateDuplicate(
                    id=str(uuid4()),
                    primary_candidate_id=previous.id,
                    duplicate_candidate_id=candidate.id,
                    duplicate_field=field,
                    matched_value=identifier,
                    status="pending_review",
                    detected_by_employee_id=actor.id,
                    detected_at=datetime.now(timezone.utc),
                )
                db.add(match)
                added.append(match)
                existing_pairs.add(pair)
        db.flush()
        return added

    def merge(
        self,
        db: Session,
        actor: Employee,
        match: CandidateDuplicate,
        resolution_note: str | None,
    ) -> CandidateDuplicate:
        self._require_reviewer(actor)
        if match.status != "pending_review":
            raise HTTPException(status_code=409, detail="Duplicate alert is already resolved.")
        primary = db.get(Candidate, match.primary_candidate_id)
        duplicate = db.get(Candidate, match.duplicate_candidate_id)
        if primary is None or duplicate is None or primary.archived_at or duplicate.archived_at:
            raise HTTPException(status_code=409, detail="Both candidates must be active to merge.")

        self._copy_missing_fields(primary, duplicate)
        for model in (
            CandidateDocument,
            Approval,
            ApprovalHistory,
            Interview,
            Notification,
            CandidateActivity,
        ):
            db.execute(
                update(model)
                .where(model.candidate_id == duplicate.id)
                .values(candidate_id=primary.id)
            )
        db.add(primary)
        db.flush()
        duplicate.archived_at = datetime.now(timezone.utc)
        duplicate.updated_at = duplicate.archived_at
        duplicate.metadata_ = {
            **(duplicate.metadata_ or {}),
            "merged_into_candidate_id": primary.id,
        }
        db.add(duplicate)
        match.status = "resolved_merged"
        match.resolved_by_employee_id = actor.id
        match.resolution_note = resolution_note
        match.resolved_at = datetime.now(timezone.utc)
        db.add(match)
        record_candidate_activity(
            db,
            candidate_id=primary.id,
            actor_id=actor.id,
            action="duplicate_merged",
            details={"duplicate_candidate_id": duplicate.id, "match_id": match.id},
        )
        db.flush()
        return match

    def dismiss(
        self,
        db: Session,
        actor: Employee,
        match: CandidateDuplicate,
        resolution_note: str | None,
    ) -> CandidateDuplicate:
        self._require_reviewer(actor)
        if match.status != "pending_review":
            raise HTTPException(status_code=409, detail="Duplicate alert is already resolved.")
        match.status = "resolved_dismissed"
        match.resolved_by_employee_id = actor.id
        match.resolution_note = resolution_note
        match.resolved_at = datetime.now(timezone.utc)
        db.add(match)
        db.flush()
        return match

    @staticmethod
    def _require_reviewer(actor: Employee) -> None:
        if normalize_role(actor.role) not in {ROLE_SUPER_ADMIN, ROLE_MANAGER}:
            raise HTTPException(
                status_code=403,
                detail="Only managers and super admins may resolve duplicate alerts.",
            )

    @staticmethod
    def _copy_missing_fields(primary: Candidate, duplicate: Candidate) -> None:
        fields = (
            "phone",
            "current_location",
            "current_employer",
            "designation",
            "total_experience_years",
            "us_it_experience_years",
            "notice_period_days",
            "work_auth_type",
            "h1b_status",
            "stamping_status",
            "h1b_validity_date",
            "stamping_consular_post",
            "i94_validity_date",
            "linked_in_url",
            "target_client",
            "requisition_id",
            "target_role",
            "expected_rate_usd_per_hour",
            "recruiter_comments",
            "resume_filename",
            "resume_version",
        )
        for field in fields:
            if getattr(primary, field) is None:
                setattr(primary, field, getattr(duplicate, field))
        if primary.recruiter_id is None:
            primary.recruiter_id = duplicate.recruiter_id
        if primary.submitted_by_employee_id is None:
            primary.submitted_by_employee_id = duplicate.submitted_by_employee_id
        for field in ("primary_skills", "secondary_skills", "certifications"):
            combined = list(dict.fromkeys((getattr(primary, field) or []) + (getattr(duplicate, field) or [])))
            setattr(primary, field, combined)
        if not primary.open_to_relocate:
            primary.open_to_relocate = duplicate.open_to_relocate
        if not primary.is_profile_verified:
            primary.is_profile_verified = duplicate.is_profile_verified
        primary.updated_at = datetime.now(timezone.utc)

    @staticmethod
    def serialize_match(db: Session, match: CandidateDuplicate) -> dict[str, Any]:
        primary = db.get(Candidate, match.primary_candidate_id)
        duplicate = db.get(Candidate, match.duplicate_candidate_id)
        return {
            "id": match.id,
            "candidate_name": duplicate.full_name if duplicate else None,
            "primary_candidate_id": match.primary_candidate_id,
            "duplicate_candidate_id": match.duplicate_candidate_id,
            "primary_candidate_name": primary.full_name if primary else None,
            "duplicate_candidate_name": duplicate.full_name if duplicate else None,
            "duplicate_field": match.duplicate_field,
            "matched_value": match.matched_value,
            "recruiter_id": primary.recruiter_id if primary else None,
            "duplicate_recruiter_id": duplicate.recruiter_id if duplicate else None,
            "detected_date": match.detected_at,
            "status": match.status,
            "resolution_note": match.resolution_note,
        }


duplicate_service = DuplicateService()
