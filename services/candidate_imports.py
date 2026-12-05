import json
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import bindparam, text
from sqlalchemy.orm import Session


def lock_candidate_imports(db: Session) -> None:
    db.execute(
        text(
            "SELECT pg_advisory_xact_lock("
            "hashtextextended('kforcetech_candidate_import', 0))"
        )
    )


def find_existing_candidate_emails(
    db: Session,
    candidates: Sequence[Mapping[str, Any]],
) -> set[str]:
    emails = sorted({
        str(candidate["Email"]).strip().lower()
        for candidate in candidates
    })
    if not emails:
        return set()

    existing = db.execute(
        text(
            "SELECT lower(email) AS email "
            "FROM public.candidates "
            "WHERE lower(email) IN :emails"
        ).bindparams(bindparam("emails", expanding=True)),
        {"emails": emails},
    ).scalars().all()
    return {str(email).lower() for email in existing}


def insert_candidate_records(
    db: Session,
    candidates: Sequence[Mapping[str, Any]],
    submitted_by_employee_id: str,
) -> None:
    statement = text(
        """
        INSERT INTO public.candidates (
            id,
            first_name,
            last_name,
            email,
            phone,
            position,
            source,
            submitted_by_employee_id,
            metadata
        )
        VALUES (
            gen_random_uuid(),
            :first_name,
            :last_name,
            :email,
            :phone,
            :position,
            'import',
            :submitted_by_employee_id,
            CAST(:metadata AS jsonb)
        )
        """
    )
    for candidate in candidates:
        name_parts = str(candidate["Candidate Name"]).strip().split(maxsplit=1)
        metadata = {
            "technical_skills": candidate.get("Technical Skills"),
            "total_experience": candidate.get("Total Experience"),
            "relevant_experience": candidate.get("Relevant Experience"),
            "current_company": candidate.get("Current Company"),
            "current_location": candidate.get("Current Location"),
            "preferred_location": candidate.get("Preferred Location"),
            "visa_status": candidate.get("Visa Status"),
            "resume_url": candidate.get("Resume URL"),
        }
        db.execute(
            statement,
            {
                "first_name": name_parts[0],
                "last_name": name_parts[1] if len(name_parts) == 2 else "",
                "email": str(candidate["Email"]).strip().lower(),
                "phone": str(candidate["Phone Number"]).strip(),
                "position": str(candidate["Position"]).strip(),
                "submitted_by_employee_id": submitted_by_employee_id,
                "metadata": json.dumps(metadata, default=str),
            },
        )
