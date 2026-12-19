from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    Numeric,
    Text,
    ForeignKey,
    Integer,
    BigInteger,
    String,
    text,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    auth_user_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), nullable=True, index=True)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    username: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    email: Mapped[str] = mapped_column(Text, nullable=False, index=True, unique=True)
    phone: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    role: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    password_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    refresh_tokens = relationship("RefreshToken", back_populates="employee", cascade="all, delete-orphan")


class RefreshToken(Base):
    __tablename__ = "auth_refresh_tokens"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    employee_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    employee = relationship("Employee", back_populates="refresh_tokens")


class LoginAttempt(Base):
    __tablename__ = "auth_login_attempts"

    identity_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    window_started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    first_name: Mapped[str] = mapped_column(Text, nullable=False)
    last_name: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    phone: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    position: Mapped[str] = mapped_column(Text, nullable=False)
    stage: Mapped[str] = mapped_column(Text, nullable=False, default="new", server_default=text("'new'"))
    source: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    submitted_by_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    recruiter_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True, index=True)
    current_location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    current_employer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    designation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    us_it_experience_years: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    notice_period_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    primary_skills: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))
    secondary_skills: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))
    certifications: Mapped[list] = mapped_column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))
    work_auth_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    h1b_status: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    stamping_status: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    h1b_validity_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    stamping_consular_post: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    i94_validity_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    open_to_relocate: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    linked_in_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True, index=True)
    is_profile_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    target_client: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    requisition_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_role: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expected_rate_usd_per_hour: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    recruiter_comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    submission_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resume_filename: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resume_version: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    archived_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    documents = relationship("CandidateDocument", back_populates="candidate", cascade="all, delete-orphan")
    interviews = relationship("Interview", back_populates="candidate")
    approvals = relationship("Approval", back_populates="candidate")
    activity = relationship("CandidateActivity", back_populates="candidate", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return " ".join(part for part in (self.first_name, self.last_name) if part)


class CandidateDocument(Base):
    __tablename__ = "candidate_documents"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    uploaded_by_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    document_type: Mapped[str] = mapped_column(Text, nullable=False, default="resume")
    original_name: Mapped[str] = mapped_column(Text, nullable=False)
    stored_name: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    candidate = relationship("Candidate", back_populates="documents")


class CandidateActivity(Base):
    __tablename__ = "candidate_activities"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    candidate = relationship("Candidate", back_populates="activity")


class CandidateDuplicate(Base):
    __tablename__ = "candidate_duplicate_matches"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    primary_candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    duplicate_candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), nullable=False, index=True)
    duplicate_field: Mapped[str] = mapped_column(Text, nullable=False)
    matched_value: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending_review", server_default=text("'pending_review'"))
    detected_by_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    resolved_by_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Interview(Base):
    __tablename__ = "interviews"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    interviewer_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="scheduled", server_default=text("'scheduled'"))
    outcome: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    interview_type: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    candidate = relationship("Candidate", back_populates="interviews")


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_by_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    reviewer_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending", server_default=text("'pending'"))
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decision_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    candidate = relationship("Candidate", back_populates="approvals")


class ApprovalHistory(Base):
    __tablename__ = "approval_history"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    approval_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("approvals.id", ondelete="CASCADE"), nullable=False, index=True)
    candidate_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    recruiter_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True, index=True)
    reviewer_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True, index=True)
    decision: Mapped[str] = mapped_column(Text, nullable=False)
    reviewer_role: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    requisition_id: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_client: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    candidate = relationship("Candidate")
    recruiter = relationship("Employee", foreign_keys=[recruiter_id])
    reviewer = relationship("Employee", foreign_keys=[reviewer_id])


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    recipient_employee_id: Mapped[str] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True)
    candidate_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("candidates.id", ondelete="SET NULL"), nullable=True)
    actor_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[str] = mapped_column(Text, nullable=False, default="system", server_default=text("'system'"))
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))

    candidate = relationship("Candidate")
    actor = relationship("Employee", foreign_keys=[actor_employee_id])


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    actor_employee_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), ForeignKey("employees.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(UUID(as_uuid=False), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    ip_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
