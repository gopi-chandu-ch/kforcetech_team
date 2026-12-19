import re
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

CandidateStage = Literal["new", "review", "interview", "selected", "rejected"]


class CandidateRecord(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str
    phone: str | None
    position: str
    stage: CandidateStage
    source: str | None
    submitted_by_employee_id: UUID | None
    metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class CandidateResponse(BaseModel):
    candidate: CandidateRecord


class CandidateListResponse(BaseModel):
    candidates: list[CandidateRecord]


class CandidateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    position: str = Field(min_length=1, max_length=160)
    stage: CandidateStage = "new"
    source: str | None = Field(default=None, max_length=160)
    submitted_by_employee_id: UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("first_name", "last_name", "position")
    @classmethod
    def normalize_required_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank.")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address.")
        return normalized

    @field_validator("phone", "source")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class CandidateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    position: str | None = Field(default=None, min_length=1, max_length=160)
    stage: CandidateStage | None = None
    source: str | None = Field(default=None, max_length=160)
    submitted_by_employee_id: UUID | None = None
    metadata: dict[str, Any] | None = None

    @field_validator(
        "first_name",
        "last_name",
        "email",
        "position",
        "stage",
        "metadata",
        mode="before",
    )
    @classmethod
    def reject_null_required_fields(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("This field must not be null.")
        return value

    @field_validator("first_name", "last_name", "position")
    @classmethod
    def normalize_optional_required_text(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank.")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_optional_email(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
            raise ValueError("Enter a valid email address.")
        return normalized

    @field_validator("phone", "source")
    @classmethod
    def normalize_nullable_text(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @field_validator("metadata", mode="before")
    @classmethod
    def reject_null_metadata(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("Metadata must be an object.")
        return value

    def fields_to_update(self) -> dict[str, Any]:
        values = self.model_dump(exclude_unset=True)
        if not values:
            raise ValueError("Provide at least one candidate field to update.")
        return values
