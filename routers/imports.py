import csv
import json
import math
import re
from io import BytesIO, StringIO

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from core.permissions import Role, require_roles
from core.security import get_current_employee
from database.connection import get_db
from schemas.auth import EmployeeIdentity
from services.candidate_imports import (
    find_existing_candidate_emails,
    lock_candidate_imports,
)

router = APIRouter(prefix="/imports", tags=["imports"])

MAX_FILE_SIZE = 10 * 1024 * 1024
REQUIRED_FIELDS = (
    "Candidate Name",
    "Email",
    "Phone Number",
    "Technical Skills",
    "Position",
)

COLUMN_ALIASES = {
    "Candidate Name": ["candidate name", "name", "full name", "candidate"],
    "Email": ["email", "email id", "e-mail", "mail id"],
    "Phone Number": [
        "phone number",
        "phone",
        "mobile",
        "mobile number",
        "contact",
        "contact number",
    ],
    "Position": [
        "position",
        "job title",
        "desired position",
        "applied position",
    ],
    "Technical Skills": [
        "technical skills",
        "skills",
        "skill set",
        "technologies",
    ],
    "Total Experience": [
        "total experience",
        "experience",
        "total exp",
        "years of experience",
    ],
    "Relevant Experience": ["relevant experience", "relevant exp"],
    "Current Company": [
        "current company",
        "company",
        "employer",
        "present company",
    ],
    "Current Location": [
        "current location",
        "location",
        "present location",
    ],
    "Preferred Location": ["preferred location", "preferred city"],
    "Visa Status": ["visa status", "visa", "work authorization"],
    "Resume URL": ["resume url", "resume", "cv link", "resume link"],
}

_COLUMN_LOOKUP = {
    name.casefold(): standard_name
    for standard_name, aliases in COLUMN_ALIASES.items()
    for name in (standard_name, *aliases)
}


def normalize_candidate_columns(candidate):
    normalized_candidate = {}

    for key, value in candidate.items():
        if key is None:
            continue

        cleaned_key = str(key).strip()
        standard_key = _COLUMN_LOOKUP.get(cleaned_key.casefold())
        normalized_key = standard_key or cleaned_key

        if normalized_key in normalized_candidate:
            raise ValueError(
                f"Multiple columns map to '{normalized_key}'."
            )

        normalized_candidate[normalized_key] = value

    return normalized_candidate


def _validate_headers(headers):
    if not headers:
        raise ValueError("File contains no headers.")

    cleaned_headers = [
        str(header).strip() if header is not None else ""
        for header in headers
    ]

    if any(not header for header in cleaned_headers):
        raise ValueError("Column headers must not be blank.")

    seen_headers = set()
    for header in cleaned_headers:
        normalized_header = header.casefold()
        if normalized_header in seen_headers:
            raise ValueError(f"Duplicate column header: '{header}'.")
        seen_headers.add(normalized_header)

    normalized_headers = normalize_candidate_columns(
        {header: None for header in cleaned_headers}
    )
    missing_fields = [
        field for field in REQUIRED_FIELDS if field not in normalized_headers
    ]
    if missing_fields:
        raise ValueError(
            "Missing required columns: " + ", ".join(missing_fields) + "."
        )

    return cleaned_headers


def validate_email(email):
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return bool(re.match(pattern, str(email).strip()))


def validate_phone(phone):
    digits = re.sub(r"\D", "", str(phone))
    return 10 <= len(digits) <= 15


def validate_candidate(candidate):
    errors = []

    name = candidate.get("Candidate Name")
    email = candidate.get("Email")
    phone = candidate.get("Phone Number")
    skills = candidate.get("Technical Skills")
    position = candidate.get("Position")

    if not name or not str(name).strip():
        errors.append("Candidate name is required.")

    if not email or not validate_email(email):
        errors.append("Invalid or missing email address.")

    if not phone or not validate_phone(phone):
        errors.append("Invalid or missing phone number.")

    if not skills or not str(skills).strip():
        errors.append("Technical skills are missing.")

    if not position or not str(position).strip():
        errors.append("Position is required.")

    for field in ("Total Experience", "Relevant Experience"):
        value = candidate.get(field)

        if value is not None and value != "":
            try:
                experience = float(value)
                if experience < 0:
                    errors.append(f"{field} cannot be negative.")
                elif not math.isfinite(experience):
                    errors.append(f"{field} must be a valid number.")
            except (ValueError, TypeError):
                errors.append(f"{field} must be a valid number.")

    return errors


def _validate_rows(headers, rows, filename, file_type):
    valid_candidates = []
    valid_row_numbers = []
    invalid_candidates = []
    seen_emails = set()

    for row_number, row in enumerate(rows, start=2):
        row_number = getattr(rows, "line_num", row_number)
        row = list(row)
        if not any(value is not None and str(value).strip() for value in row):
            continue

        row_errors = []
        if len(row) != len(headers):
            row_errors.append(
                f"Row has {len(row)} values; expected {len(headers)}."
            )

        extra_values = row[len(headers):]
        candidate_row = row[:len(headers)]
        candidate_row.extend([None] * (len(headers) - len(candidate_row)))

        candidate = normalize_candidate_columns(
            dict(zip(headers, candidate_row))
        )
        if extra_values:
            candidate["_extra_values"] = extra_values

        errors = validate_candidate(candidate)
        errors.extend(row_errors)

        email = candidate.get("Email")
        if email and validate_email(email):
            normalized_email = str(email).strip().casefold()
            if normalized_email in seen_emails:
                errors.append("Duplicate email address.")
            else:
                seen_emails.add(normalized_email)

        if errors:
            invalid_candidates.append({
                "row_number": row_number,
                "candidate": candidate,
                "errors": errors,
            })
        else:
            valid_candidates.append(candidate)
            valid_row_numbers.append(row_number)

    return {
        "status": "success",
        "filename": filename,
        "total_candidates": len(valid_candidates) + len(invalid_candidates),
        "valid_count": len(valid_candidates),
        "invalid_count": len(invalid_candidates),
        "valid_candidates": valid_candidates,
        "_valid_row_numbers": valid_row_numbers,
        "invalid_candidates": invalid_candidates,
        "message": f"{file_type} extraction and validation completed.",
    }


async def _parse_import_file(file: UploadFile):
    filename = file.filename or ""
    suffix = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if suffix not in {"csv", "xlsx"}:
        raise HTTPException(
            status_code=400,
            detail="Only CSV and Excel (.xlsx) files are allowed.",
        )

    contents = await file.read(MAX_FILE_SIZE + 1)
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must not exceed 10 MB.",
        )

    if suffix == "xlsx":
        workbook = None
        try:
            workbook = openpyxl.load_workbook(
                BytesIO(contents),
                read_only=True,
                data_only=True,
            )
            rows = workbook.active.iter_rows(values_only=True)
            header_row = next(rows, None)
            if header_row is None:
                raise ValueError("Excel file contains no data.")
            headers = _validate_headers(header_row)
            return _validate_rows(headers, rows, filename, "Excel")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail="Unable to read or validate Excel file.",
            ) from exc
        finally:
            if workbook is not None:
                workbook.close()

    try:
        csv_content = contents.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="CSV file must use UTF-8 encoding.",
        ) from exc

    try:
        reader = csv.reader(StringIO(csv_content, newline=""), strict=True)
        header_row = next(reader, None)
        headers = _validate_headers(header_row)
        return _validate_rows(headers, reader, filename, "CSV")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except csv.Error as exc:
        raise HTTPException(
            status_code=400,
            detail="Malformed CSV file.",
        ) from exc


def _public_import_report(report):
    return {
        key: value
        for key, value in report.items()
        if not key.startswith("_")
    }


@router.post(
    "/upload",
    dependencies=[Depends(require_roles(Role.ADMIN, Role.RECRUITER))],
)
async def upload_import_file(file: UploadFile = File(...)):
    report = await _parse_import_file(file)
    return _public_import_report(report)


def _mark_existing_emails(report, existing_emails):
    existing_emails = {email.lower() for email in existing_emails}
    row_numbers = report["_valid_row_numbers"]
    remaining_candidates = []
    remaining_row_numbers = []

    for candidate, row_number in zip(
        report["valid_candidates"], row_numbers
    ):
        email = str(candidate["Email"]).strip()
        if email.lower() in existing_emails:
            report["invalid_candidates"].append({
                "row_number": row_number,
                "candidate": candidate,
                "errors": ["Email address already exists."],
            })
        else:
            remaining_candidates.append(candidate)
            remaining_row_numbers.append(row_number)

    report["valid_candidates"] = remaining_candidates
    report["_valid_row_numbers"] = remaining_row_numbers
    report["valid_count"] = len(remaining_candidates)
    report["invalid_count"] = len(report["invalid_candidates"])
    report["status"] = "conflict"
    report["message"] = (
        "Candidate import conflicts with existing email addresses."
    )


@router.post(
    "/confirm",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_roles(Role.RECRUITER))],
)
async def confirm_import_file(
    file: UploadFile = File(...),
    employee: EmployeeIdentity = Depends(get_current_employee),
    db: Session = Depends(get_db),
):
    report = await _parse_import_file(file)
    if report["invalid_count"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=_public_import_report(report),
        )
    if not report["valid_candidates"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file contains no candidates to import.",
        )

    candidates = report["valid_candidates"]

    try:
        lock_candidate_imports(db)
        existing_emails = find_existing_candidate_emails(
            db,
            candidates,
        )
        if existing_emails:
            _mark_existing_emails(report, existing_emails)
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=_public_import_report(report),
            )

        approval_id = db.execute(
            text(
                """
                INSERT INTO public.candidate_import_approvals (
                    requester_employee_id,
                    filename,
                    candidate_count,
                    candidate_data
                )
                VALUES (
                    :requester_employee_id,
                    :filename,
                    :candidate_count,
                    CAST(:candidate_data AS jsonb)
                )
                RETURNING id
                """
            ),
            {
                "requester_employee_id": str(employee.id),
                "filename": report["filename"],
                "candidate_count": len(candidates),
                "candidate_data": json.dumps(candidates, default=str),
            },
        ).scalar_one()
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the candidate import.",
        ) from exc

    return {
        "status": "pending",
        "approval_id": str(approval_id),
        "filename": report["filename"],
        "candidate_count": len(candidates),
        "message": (
            "Candidate import submitted for approval. "
            "No candidates have been saved yet."
        ),
    }
