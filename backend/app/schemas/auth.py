import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.core.permissions import ROLE_ADMIN, ROLE_RECRUITER, normalize_role


class StrictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictRequest):
    login_type: Literal["ADMIN", "RECRUITER"]
    username: str | None = Field(default=None, min_length=3, max_length=64)
    email: EmailStr | None = None
    password: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def require_one_login_identifier(self):
        if (self.username is None) == (self.email is None):
            raise ValueError("Provide exactly one of username or email.")
        if self.username is not None:
            self.username = self.username.strip().lower()
            if not self.username:
                raise ValueError("Username must not be blank.")
        return self

    @field_validator("login_type")
    @classmethod
    def normalize_login_type(cls, value: str) -> str:
        normalized = value.strip().upper()
        if normalized not in {ROLE_ADMIN, ROLE_RECRUITER}:
            raise ValueError("login_type must be ADMIN or RECRUITER.")
        return normalized


class RefreshRequest(StrictRequest):
    refresh_token: str = Field(min_length=10)


class ChangePasswordRequest(StrictRequest):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=1, max_length=128)


class EmployeeOut(BaseModel):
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
    def norm_role(cls, value: str) -> str:
        role = normalize_role(value)
        if role not in {ROLE_ADMIN, ROLE_RECRUITER}:
            raise ValueError("Unsupported account role.")
        return role


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: EmployeeOut


class MessageResponse(BaseModel):
    message: str


class RecruiterCreate(StrictRequest):
    full_name: str = Field(min_length=1, max_length=160)
    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name is required.")
        return value

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", value):
            raise ValueError("Username must be 3-64 characters using letters, numbers, '.', '_' or '-'.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> EmailStr:
        return str(value).strip().lower()

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class AdminCreate(RecruiterCreate):
    pass


class RecruiterUpdate(StrictRequest):
    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    username: str | None = Field(default=None, min_length=3, max_length=64)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Full name is required.")
        return value

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,63}", value):
            raise ValueError("Username must be 3-64 characters using letters, numbers, '.', '_' or '-'.")
        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> EmailStr | None:
        return str(value).strip().lower() if value is not None else None

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None

    @model_validator(mode="after")
    def require_update(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one recruiter field to update.")
        return self


class RecruiterStatusUpdate(StrictRequest):
    is_active: bool


class ResetPasswordRequest(StrictRequest):
    new_password: str = Field(min_length=1, max_length=128)
