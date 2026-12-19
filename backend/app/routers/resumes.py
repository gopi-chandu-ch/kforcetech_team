from pathlib import Path
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import CandidateDocument, Employee
from app.services.candidate_management import candidate_management
from app.services.resume_service import (
    ALLOWED_RESUME_TYPES,
    MAX_RESUME_SIZE,
    resume_service,
)
from app.services.resume_extraction import extract_resume_fields
from app.services.event_bus import live_events


router = APIRouter(prefix="/api/v1/resumes", tags=["resumes"])


class ResumeRecord(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    candidate_id: UUID
    document_type: str
    original_name: str
    content_type: str | None
    size_bytes: int
    version: str | None
    created_at: datetime


class ResumeMetadataUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_name: str | None = Field(default=None, min_length=1, max_length=255)
    version: str | None = Field(default=None, min_length=1, max_length=80)

    @field_validator("original_name", "version")
    @classmethod
    def strip_value(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value.strip():
            raise ValueError("This value must not be blank.")
        return value.strip()


class ResumeExtractionRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    fullName: str = ""
    email: str = ""
    phone: str = ""
    currentLocation: str = ""
    designation: str = ""
    currentEmployer: str = ""
    totalExperienceYears: float | None = None
    usItExperienceYears: float | None = None
    noticePeriodDays: int | None = None
    primarySkills: list[str] = Field(default_factory=list)
    secondarySkills: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    workAuthType: str = ""
    h1bStatus: str = ""
    stampingStatus: str = ""
    h1bValidityDate: str = ""
    stampingConsularPost: str = ""
    i94ValidityDate: str = ""
    openToRelocate: bool = False
    linkedInUrl: str = ""
    targetClient: str = ""
    requisitionId: str = ""
    targetRole: str = ""
    expectedRateUsdPerHour: float | None = None
    resumeFileName: str = ""
    resumeFileSize: str = ""


@router.post("/extract", response_model=ResumeExtractionRecord)
async def extract_resume(
    file: UploadFile = File(...),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, object]:
    content = await file.read(MAX_RESUME_SIZE + 1)
    if len(content) > MAX_RESUME_SIZE:
        raise HTTPException(status_code=413, detail="Resume exceeds the 10 MB size limit.")
    original_name = file.filename or ""
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_RESUME_TYPES:
        raise HTTPException(status_code=415, detail="This resume file format is not permitted.")
    fields = extract_resume_fields(original_name, content)
    fields.pop("text", None)
    return fields


def _record(document: CandidateDocument) -> dict[str, object]:
    return {
        "id": document.id,
        "candidate_id": document.candidate_id,
        "document_type": document.document_type,
        "original_name": document.original_name,
        "content_type": document.content_type,
        "size_bytes": document.size_bytes,
        "version": document.version,
        "created_at": document.created_at,
    }


def _safe_download_name(name: str) -> str:
    safe = Path(name.replace("\\", "/")).name
    if not safe or safe in {".", ".."}:
        raise HTTPException(status_code=404, detail="Resume file not found.")
    return safe


@router.post(
    "/upload/{candidate_id}",
    response_model=ResumeRecord,
    status_code=status.HTTP_201_CREATED,
)
async def upload_resume(
    candidate_id: UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, object]:
    candidate = candidate_management.get_visible_candidate(db, str(candidate_id), actor)
    content = await file.read(MAX_RESUME_SIZE + 1)
    document = resume_service.upload(
        db, actor, candidate, file.filename or "", content
    )
    db.commit()
    live_events.publish("candidates")
    live_events.publish("resumes")
    return _record(document)


@router.get("/{resume_id}", response_model=ResumeRecord)
def get_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, object]:
    document, _ = resume_service.get_visible_resume(
        db, str(resume_id), actor
    )
    return _record(document)


@router.get("/{resume_id}/download")
def download_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> FileResponse:
    document, _ = resume_service.get_visible_resume(
        db, str(resume_id), actor
    )
    return FileResponse(
        resume_service.file_path(document),
        filename=_safe_download_name(document.original_name),
        media_type=document.content_type or "application/octet-stream",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/{resume_id}/preview")
def preview_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> FileResponse:
    document, _ = resume_service.get_visible_resume(
        db, str(resume_id), actor
    )
    if document.content_type != ALLOWED_RESUME_TYPES[".pdf"]:
        raise HTTPException(
            status_code=415,
            detail="Inline preview is available for PDF resumes only.",
        )
    return FileResponse(
        resume_service.file_path(document),
        media_type="application/pdf",
        filename=_safe_download_name(document.original_name),
        content_disposition_type="inline",
        headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.put("/{resume_id}", response_model=ResumeRecord)
def update_resume(
    resume_id: UUID,
    payload: ResumeMetadataUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> dict[str, object]:
    document, candidate = resume_service.get_visible_resume(
        db, str(resume_id), actor
    )
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=422, detail="Provide resume metadata to update.")
    document = resume_service.update_metadata(
        db,
        actor,
        document,
        candidate,
        values.get("original_name"),
        values.get("version"),
    )
    return _record(document)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    actor: Employee = Depends(get_current_active_user),
) -> Response:
    document, candidate = resume_service.get_visible_resume(
        db, str(resume_id), actor
    )
    resume_service.delete(db, actor, document, candidate)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
