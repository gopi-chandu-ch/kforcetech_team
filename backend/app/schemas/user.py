from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.permissions import ROLE_RECRUITER, normalize_role


class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=160)
    username: str | None = Field(default=None, min_length=3, max_length=64)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=1, max_length=128)
    role: str = ROLE_RECRUITER
    is_active: bool = True
    manager_id: UUID | None = None

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name is required.")
        return value

    @field_validator("role")
    @classmethod
    def clean_role(cls, value: str) -> str:
        return normalize_role(value)


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class UserOut(BaseModel):
    id: UUID
    full_name: str
    username: str
    email: str
    phone: str | None = None
    role: str
    is_active: bool
    must_change_password: bool
    last_login_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    @field_validator("role")
    @classmethod
    def clean_role(cls, value: str) -> str:
        role = normalize_role(value)
        if role not in {"ADMIN", ROLE_RECRUITER}:
            raise ValueError("Unsupported role.")
        return role
