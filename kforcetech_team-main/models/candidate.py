from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.candidate_types import CandidateStatus, PipelineStage
from database.base import Base


class Candidate(Base):
    __tablename__ = "candidates"

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100), index=True)
    last_name: Mapped[str] = mapped_column(String(100), index=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source: Mapped[str | None] = mapped_column(String(100), nullable=True)
    status: Mapped[CandidateStatus] = mapped_column(
        Enum(CandidateStatus, native_enum=False),
        default=CandidateStatus.NEW,
    )
    recruiter_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    stage: Mapped[PipelineStage] = mapped_column(
        Enum(PipelineStage, native_enum=False),
        default=PipelineStage.SOURCING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    pipeline_history: Mapped[list["PipelineHistory"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
        order_by="PipelineHistory.changed_at",
    )


class PipelineHistory(Base):
    __tablename__ = "pipeline_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    candidate_id: Mapped[int] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), index=True
    )
    from_stage: Mapped[PipelineStage | None] = mapped_column(
        Enum(PipelineStage, native_enum=False), nullable=True
    )
    to_stage: Mapped[PipelineStage] = mapped_column(
        Enum(PipelineStage, native_enum=False)
    )
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    candidate: Mapped[Candidate] = relationship(back_populates="pipeline_history")
