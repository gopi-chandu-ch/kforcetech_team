from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from core.permissions import Role, require_roles
from schemas.resume_extraction import ResumeExtractionResponse
from services.resume_extraction import ResumeExtractionError, extract_resume

router = APIRouter(
    prefix="/resumes",
    tags=["resumes"],
    dependencies=[
        Depends(
            require_roles(
                Role.ADMIN,
                Role.SUPER_ADMIN,
                Role.MANAGER,
                Role.RECRUITER,
            )
        )
    ],
)

MAX_UPLOAD_SIZE = 10 * 1024 * 1024
DOCX_MIME_TYPES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/zip",
}


def _validate_upload(file: UploadFile, contents: bytes) -> str:
    filename = (file.filename or "").strip()
    if not filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A resume filename is required.",
        )

    extension = Path(filename).suffix.casefold()
    if extension not in {".pdf", ".docx"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF and DOCX resume files are supported.",
        )
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded resume is empty.",
        )
    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Resume file size must not exceed 10 MB.",
        )

    declared_mime = (file.content_type or "").casefold().split(";", 1)[0].strip()
    if extension == ".pdf":
        if declared_mime not in {"application/pdf", "application/x-pdf"}:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="The uploaded PDF has an invalid MIME type.",
            )
        if not contents.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="The uploaded file is not a valid PDF.",
            )
        return extension

    if declared_mime not in DOCX_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="The uploaded DOCX has an invalid MIME type.",
        )
    try:
        with ZipFile(BytesIO(contents)) as archive:
            if "[Content_Types].xml" not in archive.namelist():
                raise BadZipFile
            if archive.getinfo("[Content_Types].xml").file_size > 1024 * 1024:
                raise BadZipFile
            content_types = archive.read("[Content_Types].xml").lower()
            if b"wordprocessingml.document.main+xml" not in content_types:
                raise BadZipFile
    except (BadZipFile, OSError):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="The uploaded file is not a valid DOCX document.",
        ) from None
    return extension


@router.post(
    "/extract",
    response_model=ResumeExtractionResponse,
)
async def extract_uploaded_resume(file: UploadFile = File(...)):
    contents = await file.read(MAX_UPLOAD_SIZE + 1)
    extension = _validate_upload(file, contents)
    try:
        extraction = extract_resume(contents, extension)
    except ResumeExtractionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    return {
        "filename": (file.filename or "resume")[:255],
        **extraction,
    }
