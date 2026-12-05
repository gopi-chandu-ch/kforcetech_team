from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


ApprovalStatus = Literal["pending", "approved", "rejected"]


class ApprovalSummary(BaseModel):
    id: UUID
    requester_employee_id: UUID
    status: ApprovalStatus
    filename: str
    candidate_count: int
    reviewer_employee_id: UUID | None
    created_at: datetime
    reviewed_at: datetime | None
    rejection_reason: str | None


class ApprovalDetail(ApprovalSummary):
    candidates: list[dict[str, Any]]


class RejectApprovalRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def reject_blank_reason(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Rejection reason must not be blank.")
        return normalized
