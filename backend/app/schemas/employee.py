from datetime import datetime
from typing import Any, Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field, field_validator
from app.core.permissions import normalize_role


class EmployeeCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=160)
    email: EmailStr
    role: str = Field(min_length=2, max_length=64)
    is_active: bool = True
    auth_user_id: UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("This field must not be blank.")
        return v

    @field_validator("role")
    @classmethod
    def norm_role(cls, v: str) -> str:
        return normalize_role(v)


class EmployeeUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    email: Optional[EmailStr] = None
    role: Optional[str] = Field(default=None, min_length=2, max_length=64)
    is_active: Optional[bool] = None
    auth_user_id: Optional[UUID] = None
    metadata: Optional[dict[str, Any]] = None
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.strip()
        if not v:
            raise ValueError("This field must not be blank.")
        return v

    @field_validator("role")
    @classmethod
    def norm_role(cls, v: Optional[str]) -> Optional[str]:
        return normalize_role(v) if v else v


class EmployeeOut(BaseModel):
    id: UUID
    auth_user_id: UUID | None = None
    full_name: str
    email: str
    role: str
    is_active: bool
    last_login_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    @field_validator("role")
    @classmethod
    def norm_role(cls, v: str) -> str:
        return normalize_role(v)
