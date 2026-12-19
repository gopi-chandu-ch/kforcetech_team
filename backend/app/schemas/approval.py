from datetime import datetime
from typing import Optional, Literal
from uuid import UUID
from pydantic import BaseModel, Field

ApprovalStatus = Literal["pending", "approved", "rejected"]

class ApprovalCreate(BaseModel):
    candidate_id: UUID
    comments: Optional[str] = Field(default=None, max_length=2000)

class ApprovalDecision(BaseModel):
    comments: Optional[str] = Field(default=None, max_length=2000)

class ApprovalOut(BaseModel):
    id: UUID
    candidate_id: UUID
    requested_by_employee_id: Optional[UUID] = None
    reviewer_employee_id: Optional[UUID] = None
    status: str
    comments: Optional[str] = None
    decision_notes: Optional[str] = None
    decided_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
