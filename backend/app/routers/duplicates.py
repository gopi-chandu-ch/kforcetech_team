from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Employee
from app.services.duplicate_service import duplicate_service


router = APIRouter(prefix="/api/v1/duplicates", tags=["duplicates"])


class DuplicateResolution(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comments: str | None = Field(default=None, max_length=2000)


class DuplicateRecord(BaseModel):
    id: UUID
    candidate_name: str | None
    primary_candidate_id: UUID
    duplicate_candidate_id: UUID
    primary_candidate_name: str | None
    duplicate_candidate_name: str | None
    duplicate_field: Literal["Email", "Phone", "LinkedIn URL"]
    matched_value: str
    recruiter_id: UUID | None
    duplicate_recruiter_id: UUID | None
    detected_date: datetime
    status: Literal[
        "Pending Review", "Resolved - Merged", "Resolved - Dismissed"
    ]
    resolution_note: str | None


def _format_match(db: Session, match: Any) -> dict[str, Any]:
    result = duplicate_service.serialize_match(db, match)
    result["status"] = {
        "pending_review": "Pending Review",
        "resolved_merged": "Resolved - Merged",
        "resolved_dismissed": "Resolved - Dismissed",
    }.get(result["status"], result["status"])
    result["duplicate_field"] = {
        "email": "Email",
        "phone": "Phone",
        "linked_in_url": "LinkedIn URL",
    }.get(result["duplicate_field"], result["duplicate_field"])
    return result


@router.get("")
def list_duplicates(
    status: Literal[
        "Pending Review",
        "Resolved - Merged",
        "Resolved - Dismissed",
        "pending_review",
        "resolved_merged",
        "resolved_dismissed",
    ]
    | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    status_key = {
        "Pending Review": "pending_review",
        "Resolved - Merged": "resolved_merged",
        "Resolved - Dismissed": "resolved_dismissed",
    }.get(status, status)
    matches, total = duplicate_service.list_matches(
        db, actor, status=status_key, page=page, page_size=page_size
    )
    return {
        "duplicates": [_format_match(db, match) for match in matches],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{match_id}", response_model=DuplicateRecord)
def get_duplicate(
    match_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    match = duplicate_service.get_visible_match(db, str(match_id), actor)
    return _format_match(db, match)


@router.post("/scan")
def scan_duplicates(
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    matches = duplicate_service.scan(db, actor)
    return {
        "detected": len(matches),
        "duplicates": [_format_match(db, match) for match in matches],
    }


@router.post("/{match_id}/resolve", response_model=DuplicateRecord)
def resolve_duplicate(
    match_id: UUID,
    payload: DuplicateResolution | None = None,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    match = duplicate_service.get_visible_match(db, str(match_id), actor)
    match = duplicate_service.merge(
        db, actor, match, payload.comments if payload else None
    )
    return _format_match(db, match)


@router.post("/{match_id}/dismiss", response_model=DuplicateRecord)
def dismiss_duplicate(
    match_id: UUID,
    payload: DuplicateResolution | None = None,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, Any]:
    match = duplicate_service.get_visible_match(db, str(match_id), actor)
    match = duplicate_service.dismiss(
        db, actor, match, payload.comments if payload else None
    )
    return _format_match(db, match)
