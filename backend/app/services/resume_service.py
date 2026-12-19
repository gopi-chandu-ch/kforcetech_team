import re
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Candidate, CandidateDocument, Employee
from app.services.candidate_management import candidate_visibility, record_candidate_activity


MAX_RESUME_SIZE = 10 * 1024 * 1024
ALLOWED_RESUME_TYPES = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".rtf": "application/rtf",
    ".txt": "text/plain",
}
RESUME_STORAGE = Path(__file__).resolve().parents[2] / "uploads" / "resumes"


def validate_resume(name: str, content: bytes) -> str:
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED_RESUME_TYPES:
        raise HTTPException(status_code=415, detail="This resume file format is not permitted.")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded resume is empty.")
    if len(content) > MAX_RESUME_SIZE:
        raise HTTPException(status_code=413, detail="Resume exceeds the 10 MB size limit.")
    valid_signature = {
        ".pdf": content.startswith(b"%PDF-"),
        ".doc": content.startswith(bytes.fromhex("D0CF11E0A1B11AE1")),
        ".docx": content.startswith(b"PK\x03\x04"),
        ".rtf": content.lstrip().startswith(b"{\\rtf"),
        ".txt": _is_utf8_text(content),
    }[suffix]
    if not valid_signature:
        raise HTTPException(
            status_code=400,
            detail="The file content does not match its permitted extension.",
        )
    return suffix


def _is_utf8_text(content: bytes) -> bool:
    try:
        content.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _safe_storage_path(stored_name: str) -> Path:
    path = (RESUME_STORAGE / stored_name).resolve()
    if path.parent != RESUME_STORAGE.resolve():
        raise HTTPException(status_code=404, detail="Resume file not found.")
    return path


class ResumeService:
    def get_visible_candidate(
        self, db: Session, candidate_id: str, actor: Employee
    ) -> Candidate:
        candidate = db.execute(
            select(Candidate).where(
                Candidate.id == candidate_id,
                Candidate.archived_at.is_(None),
                candidate_visibility(actor),
            )
        ).scalar_one_or_none()
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")
        return candidate

    def get_visible_resume(
        self, db: Session, resume_id: str, actor: Employee
    ) -> tuple[CandidateDocument, Candidate]:
        row = db.execute(
            select(CandidateDocument, Candidate)
            .join(Candidate, Candidate.id == CandidateDocument.candidate_id)
            .where(
                CandidateDocument.id == resume_id,
                Candidate.archived_at.is_(None),
                candidate_visibility(actor),
            )
        ).first()
        if row is None:
            raise HTTPException(status_code=404, detail="Resume not found.")
        return row[0], row[1]

    def upload(
        self,
        db: Session,
        actor: Employee,
        candidate: Candidate,
        original_name: str,
        content: bytes,
    ) -> CandidateDocument:
        suffix = validate_resume(original_name, content)
        RESUME_STORAGE.mkdir(parents=True, exist_ok=True)
        stored_name = f"{uuid4().hex}{suffix}"
        path = _safe_storage_path(stored_name)
        path.write_bytes(content)
        try:
            previous_versions = db.execute(
                select(CandidateDocument.id).where(
                    CandidateDocument.candidate_id == candidate.id
                )
            ).scalars().all()
            document = CandidateDocument(
                id=str(uuid4()),
                candidate_id=candidate.id,
                uploaded_by_employee_id=actor.id,
                document_type="resume",
                original_name=_sanitize_filename(original_name),
                stored_name=stored_name,
                content_type=ALLOWED_RESUME_TYPES[suffix],
                size_bytes=len(content),
                storage_path=str(path),
                version=f"v{len(previous_versions) + 1}",
            )
            candidate.resume_filename = document.original_name
            candidate.resume_version = document.version
            db.add_all([document, candidate])
            record_candidate_activity(
                db,
                candidate_id=candidate.id,
                actor_id=actor.id,
                action="resume_uploaded",
                details={"resume_id": document.id, "version": document.version},
            )
            db.flush()
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return document

    def update_metadata(
        self,
        db: Session,
        actor: Employee,
        document: CandidateDocument,
        candidate: Candidate,
        original_name: str | None,
        version: str | None,
    ) -> CandidateDocument:
        if original_name is not None:
            document.original_name = _sanitize_filename(original_name)
        if version is not None:
            document.version = version.strip()
        latest_id = db.execute(
            select(CandidateDocument.id)
            .where(CandidateDocument.candidate_id == candidate.id)
            .order_by(CandidateDocument.created_at.desc(), CandidateDocument.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        if latest_id == document.id:
            candidate.resume_filename = document.original_name
            candidate.resume_version = document.version
        db.add_all([document, candidate])
        record_candidate_activity(
            db,
            candidate_id=candidate.id,
            actor_id=actor.id,
            action="resume_metadata_updated",
            details={"resume_id": document.id},
        )
        db.flush()
        return document

    def delete(
        self,
        db: Session,
        actor: Employee,
        document: CandidateDocument,
        candidate: Candidate,
    ) -> None:
        file_path = _safe_storage_path(document.stored_name)
        db.delete(document)
        db.flush()
        next_document = db.execute(
            select(CandidateDocument)
            .where(CandidateDocument.candidate_id == candidate.id)
            .order_by(CandidateDocument.created_at.desc(), CandidateDocument.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        candidate.resume_filename = next_document.original_name if next_document else None
        candidate.resume_version = next_document.version if next_document else None
        record_candidate_activity(
            db,
            candidate_id=candidate.id,
            actor_id=actor.id,
            action="resume_deleted",
            details={"resume_id": document.id},
        )
        db.flush()
        file_path.unlink(missing_ok=True)

    @staticmethod
    def file_path(document: CandidateDocument) -> Path:
        path = _safe_storage_path(document.stored_name)
        if not path.is_file():
            raise HTTPException(status_code=404, detail="Resume file not found.")
        return path


def _sanitize_filename(name: str) -> str:
    base = Path(name.replace("\\", "/")).name
    clean = re.sub(r"[\x00-\x1f\x7f]", "", base).strip()
    if not clean or clean in {".", ".."}:
        raise HTTPException(status_code=400, detail="A valid resume filename is required.")
    return clean[:255]


resume_service = ResumeService()
