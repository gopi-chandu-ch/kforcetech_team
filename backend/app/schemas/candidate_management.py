import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


CandidateStage = Literal["new", "review", "interview", "selected", "rejected"]
ApprovalStatus = Literal[
    "Pending Approval", "Approved", "Rejected", "Changes Requested"
]


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class CandidateFields(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    full_name: str | None = Field(default=None, min_length=1, max_length=241)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    current_location: str | None = Field(default=None, max_length=200)
    current_employer: str | None = Field(default=None, max_length=200)
    designation: str | None = Field(default=None, max_length=200)
    total_experience_years: float | None = Field(default=None, ge=0, le=80)
    us_it_experience_years: float | None = Field(default=None, ge=0, le=80)
    notice_period_days: int | None = Field(default=None, ge=0, le=3650)
    primary_skills: list[str] = Field(default_factory=list, max_length=100)
    secondary_skills: list[str] = Field(default_factory=list, max_length=100)
    certifications: list[str] = Field(default_factory=list, max_length=100)
    work_auth_type: str | None = Field(default=None, max_length=120)
    h1b_status: str | None = Field(default=None, max_length=120)
    stamping_status: str | None = Field(default=None, max_length=120)
    h1b_validity_date: date | None = None
    stamping_consular_post: str | None = Field(default=None, max_length=200)
    i94_validity_date: date | None = None
    open_to_relocate: bool = False
    linked_in_url: str | None = Field(default=None, max_length=2048)
    target_client: str | None = Field(default=None, max_length=200)
    requisition_id: str | None = Field(default=None, max_length=120)
    target_role: str | None = Field(default=None, max_length=200)
    expected_rate_usd_per_hour: Decimal | None = Field(default=None, ge=0, le=10000)
    recruiter_comments: str | None = Field(default=None, max_length=10000)
    submission_date: datetime | None = None
    stage: CandidateStage = "new"
    source: str | None = Field(default=None, max_length=160)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address.")
        return normalized

    @field_validator(
        "full_name",
        "phone",
        "current_location",
        "current_employer",
        "designation",
        "work_auth_type",
        "h1b_status",
        "stamping_status",
        "stamping_consular_post",
        "linked_in_url",
        "target_client",
        "requisition_id",
        "target_role",
        "recruiter_comments",
        "source",
    )
    @classmethod
    def trim_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator("primary_skills", "secondary_skills", "certifications")
    @classmethod
    def clean_string_lists(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if len(cleaned) != len(set(cleaned)):
            raise ValueError("List values must be unique.")
        return cleaned


class CandidateCreate(CandidateFields):
    full_name: str = Field(min_length=1, max_length=241)
    email: str = Field(max_length=254)
    recruiter_id: UUID | None = None
    is_draft: bool = False


class CandidateUpdate(CandidateFields):
    full_name: str | None = Field(default=None, min_length=1, max_length=241)
    email: str | None = Field(default=None, max_length=254)

    @field_validator("full_name", "email", mode="before")
    @classmethod
    def reject_null_identity(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("This field must not be null.")
        return value

    @field_validator("stage", mode="before")
    @classmethod
    def reject_null_stage(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("Stage must not be null.")
        return value

    def fields_to_update(self) -> dict[str, Any]:
        values = self.model_dump(exclude_unset=True)
        if not values:
            raise ValueError("Provide at least one candidate field to update.")
        return values


class CandidateRecord(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    id: UUID
    full_name: str
    email: str
    phone: str | None = None
    current_location: str | None = None
    current_employer: str | None = None
    designation: str | None = None
    total_experience_years: float | None = None
    us_it_experience_years: float | None = None
    notice_period_days: int | None = None
    primary_skills: list[str]
    secondary_skills: list[str]
    certifications: list[str]
    work_auth_type: str | None = None
    h1b_status: str | None = None
    stamping_status: str | None = None
    h1b_validity_date: date | None = None
    stamping_consular_post: str | None = None
    i94_validity_date: date | None = None
    open_to_relocate: bool
    linked_in_url: str | None = None
    is_profile_verified: bool
    target_client: str | None = None
    requisition_id: str | None = None
    target_role: str | None = None
    expected_rate_usd_per_hour: Decimal | None = None
    recruiter_id: UUID | None = None
    recruiter_name: str | None = None
    recruiter_comments: str | None = None
    submission_date: datetime | None = None
    approval_status: ApprovalStatus | Literal["Draft"]
    reviewed_by: str | None = None
    review_date: datetime | None = None
    reviewer_comments: str | None = None
    resume_id: UUID | None = None
    resume_file_name: str | None = Field(default=None, alias="resumeFileName")
    resume_file_size: str | None = Field(default=None, alias="resumeFileSize")
    resume_version: str | None = None
    stage: CandidateStage
    source: str | None = None
    archived_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class CandidatePage(BaseModel):
    candidates: list[CandidateRecord]
    total: int
    page: int
    page_size: int


class CandidateEnvelope(BaseModel):
    candidate: CandidateRecord


class CandidateAssignment(BaseModel):
    recruiter_id: UUID | None


class CandidateStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ApprovalStatus
    comments: str | None = Field(default=None, max_length=10000)


class CandidateActivityRecord(BaseModel):
    id: UUID
    action: str
    details: dict[str, Any]
    actor_employee_id: UUID | None
    created_at: datetime
