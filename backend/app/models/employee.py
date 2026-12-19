import re
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmployeeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(min_length=1, max_length=160)
    email: str = Field(max_length=254)
    role: str = Field(min_length=2, max_length=64)
    is_active: bool = True
    auth_user_id: UUID | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("full_name", "role")
    @classmethod
    def strip_text(cls, value: str) -> str:
        result = value.strip()
        if not result:
            raise ValueError("This field must not be blank.")
        return result

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        result = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", result):
            raise ValueError("Enter a valid email address.")
        return result


class EmployeeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=1, max_length=160)
    email: str | None = Field(default=None, max_length=254)
    role: str | None = Field(default=None, min_length=2, max_length=64)
    is_active: bool | None = None
    auth_user_id: UUID | None = None
    metadata: dict[str, Any] | None = None

    @field_validator("full_name", "role", "email", "is_active", "metadata", mode="before")
    @classmethod
    def reject_null_values(cls, value: Any) -> Any:
        if value is None:
            raise ValueError("This field must not be null.")
        return value

    @field_validator("full_name", "role")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        result = value.strip()
        if not result:
            raise ValueError("This field must not be blank.")
        return result

    @field_validator("email")
    @classmethod
    def normalize_optional_email(cls, value: str | None) -> str | None:
        result = value.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", result):
            raise ValueError("Enter a valid email address.")
        return result

    def fields_to_update(self) -> dict[str, Any]:
        values = self.model_dump(exclude_unset=True)
        if not values:
            raise ValueError("Provide at least one employee field to update.")
        return values
