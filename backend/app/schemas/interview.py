from datetime import datetime
from typing import Optional, Literal
from uuid import UUID
from pydantic import BaseModel, Field

InterviewStatus = Literal["scheduled", "completed", "cancelled"]

class InterviewCreate(BaseModel):
    candidate_id: UUID
    interviewer_employee_id: Optional[UUID] = None
    scheduled_at: datetime
    status: InterviewStatus = "scheduled"
    interview_type: Optional[str] = Field(default=None, max_length=120)
    location: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = None

class InterviewUpdate(BaseModel):
    interviewer_employee_id: Optional[UUID] = None
    scheduled_at: Optional[datetime] = None
    status: Optional[InterviewStatus] = None
    interview_type: Optional[str] = Field(default=None, max_length=120)
    location: Optional[str] = Field(default=None, max_length=255)
    notes: Optional[str] = None
    outcome: Optional[str] = None
    feedback: Optional[str] = None

class InterviewOut(BaseModel):
    id: UUID
    candidate_id: UUID
    interviewer_employee_id: Optional[UUID] = None
    scheduled_at: datetime
    status: str
    outcome: Optional[str] = None
    interview_type: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    feedback: Optional[str] = None
    created_at: datetime
    updated_at: datetime
