from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from core.candidate_types import CandidateStatus, PipelineStage


class CandidateCreate(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: str = Field(
        min_length=3,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    phone: str | None = Field(default=None, max_length=50)
    source: str | None = Field(default=None, max_length=100)
    recruiter_id: str | None = Field(default=None, max_length=100)


class CandidateUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: str | None = Field(
        default=None,
        min_length=3,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    phone: str | None = Field(default=None, max_length=50)
    source: str | None = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def reject_null_required_fields(self) -> "CandidateUpdate":
        for field in ("first_name", "last_name", "email"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: str
    phone: str | None
    source: str | None
    status: CandidateStatus
    recruiter_id: str | None
    stage: PipelineStage
    created_at: datetime
    updated_at: datetime


class CandidateStatusUpdate(BaseModel):
    status: CandidateStatus


class RecruiterAssignment(BaseModel):
    recruiter_id: str | None = Field(default=None, min_length=1, max_length=100)


class StageUpdate(BaseModel):
    stage: PipelineStage


class PipelineHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    from_stage: PipelineStage | None
    to_stage: PipelineStage
    changed_at: datetime
