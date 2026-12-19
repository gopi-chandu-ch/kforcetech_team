from datetime import datetime
from typing import Any, Optional, Literal
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator

CandidateStage = Literal["new", "review", "interview", "selected", "rejected"]


class CandidateBase(BaseModel):
    first_name: str = Field(min_length=1, max_length=120)
    last_name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=40)
    position: str = Field(min_length=1, max_length=160)
    stage: CandidateStage = "new"
    source: Optional[str] = Field(default=None, max_length=160)
    submitted_by_employee_id: Optional[UUID] = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("first_name", "last_name", "position")
    @classmethod
    def clean_text(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("This field must not be blank.")
        return v

    @field_validator("phone", "source")
    @classmethod
    def clean_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        return v or None


class CandidateCreate(CandidateBase):
    pass


class CandidateUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=40)
    position: Optional[str] = Field(default=None, min_length=1, max_length=160)
    stage: Optional[CandidateStage] = None
    source: Optional[str] = Field(default=None, max_length=160)
    submitted_by_employee_id: Optional[UUID] = None
    metadata: Optional[dict[str, Any]] = None

    @field_validator("first_name", "last_name", "position")
    @classmethod
    def clean_text(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("This field must not be blank.")
        return v

    @field_validator("phone", "source")
    @classmethod
    def clean_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = v.strip()
        return v or None


class CandidateOut(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    position: str
    stage: str
    source: Optional[str] = None
    submitted_by_employee_id: Optional[UUID] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime


class CandidateListOut(BaseModel):
    items: list[CandidateOut]
    total: int
    page: int
    page_size: int
