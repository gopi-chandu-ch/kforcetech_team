from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel

class NotificationOut(BaseModel):
    id: UUID
    recipient_employee_id: UUID
    candidate_id: Optional[UUID] = None
    title: str
    body: str
    is_read: bool = False
    read_at: Optional[datetime] = None
    created_at: datetime
