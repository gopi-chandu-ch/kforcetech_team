import re
from io import BytesIO
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pypdf import PdfReader
from docx import Document


SKILL_TERMS = [
    "Java", "Spring Boot", "Microservices", "AWS", "Python", "React",
    "Node.js", "TypeScript", "JavaScript", "Snowflake", "dbt", "Kubernetes",
    "Docker", "Kafka", "Terraform", "SQL", "PostgreSQL", "MongoDB",
    "Angular", "DevOps", "CI/CD", "Jenkins", "Azure", "GCP",
    "Salesforce", "Apex", "SAP", "Playwright", "Cypress",
]


def extract_resume_text(original_name: str, content: bytes) -> str:
    suffix = Path(original_name).suffix.lower()
    try:
        if suffix == ".pdf":
            reader = PdfReader(BytesIO(content))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        elif suffix == ".docx":
            document = Document(BytesIO(content))
            text = "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
                if paragraph.text.strip()
            )
        elif suffix in {".txt", ".rtf"}:
            text = content.decode("utf-8", errors="replace")
            if suffix == ".rtf":
                text = re.sub(r"\\'[0-9a-fA-F]{2}", " ", text)
                text = re.sub(r"\\[a-zA-Z]+\d*\s?|[{}]", " ", text)
        else:
            raise HTTPException(
                status_code=422,
                detail="Text extraction is not available for legacy .doc resumes.",
            )
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=422,
            detail="Unable to extract text from this resume.",
        ) from error

    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 20:
        raise HTTPException(
            status_code=422,
            detail="No extractable text was found. Scanned PDFs may require OCR.",
        )
    return text


def extract_resume_fields(original_name: str, content: bytes) -> dict[str, Any]:
    text = extract_resume_text(original_name, content)
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    email_match = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", text, re.I)
    phone_match = re.search(
        r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,4}",
        text,
    )

    name = ""
    for line in lines[:8]:
        candidate = re.sub(r"[_|]+", " ", line).strip(" ,-")
        if (
            len(candidate.split()) in {2, 3, 4}
            and not re.search(r"[@:|]|resume|curriculum|linkedin|phone|email", candidate, re.I)
            and re.match(r"[A-Za-z][A-Za-z .'-]+$", candidate)
        ):
            name = candidate
            break

    lower_text = text.lower()
    skills_with_positions: list[tuple[int, str]] = []
    for skill in SKILL_TERMS:
        match = re.search(rf"(?<![A-Za-z0-9]){re.escape(skill)}(?![A-Za-z0-9])", text, re.I)
        if match:
            skills_with_positions.append((match.start(), skill))
    skills = [
        skill
        for _, skill in sorted(skills_with_positions, key=lambda item: item[0])
    ]

    experience_match = re.search(
        r"(?:total\s*(?:it\s*)?experience|overall\s*experience|experience)\s*(?:of\s*)?[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:\+?\s*(?:years?|yrs?|y))",
        text,
        re.I,
    )
    if not experience_match:
        experience_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:\+?\s*(?:years?|yrs?|y))\b", text, re.I)
    total_experience = float(experience_match.group(1)) if experience_match else None
    if total_experience is not None and not 0 <= total_experience <= 80:
        total_experience = None

    us_match = re.search(
        r"(?:US\s*(?:IT\s*)?experience|US experience)\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:\+?\s*(?:years?|yrs?|y))",
        text,
        re.I,
    )
    us_experience = float(us_match.group(1)) if us_match else None
    if us_experience is not None and not 0 <= us_experience <= 80:
        us_experience = None

    designation = ""
    employer = ""
    designation_match = re.search(
        r"(?:current\s*(?:designation|role)|designation|role)\s*[:\-]\s*(.{2,100})",
        text,
        re.I,
    )
    if designation_match:
        designation = re.split(r"[\n\r]", designation_match.group(1).strip())[0].strip(" .,-")
    employer_match = re.search(
        r"(?:current\s*(?:company|employer)|company|employer)\s*[:\-]\s*(.{2,150})",
        text,
        re.I,
    )
    if employer_match:
        employer = re.split(r"[\n\r]", employer_match.group(1).strip())[0].strip(" .,-")

    location = ""
    location_match = re.search(
        r"(?:current\s*location|location|address)\s*[:\-]\s*(.{2,150})",
        text,
        re.I,
    )
    if location_match:
        location = re.split(r"[\n\r]", location_match.group(1).strip())[0].strip(" .,-")

    notice_match = re.search(
        r"(?:notice\s*period)\s*[:\-]?\s*(\d+)\s*(?:days?|d)",
        text,
        re.I,
    )
    notice_period = int(notice_match.group(1)) if notice_match else None

    linkedin_match = re.search(r"https?://(?:www\.)?linkedin\.com/[^\s]+", text, re.I)

    return {
        "fullName": name,
        "email": email_match.group(0).lower() if email_match else "",
        "phone": re.sub(r"\s+", " ", phone_match.group(0)).strip() if phone_match else "",
        "currentLocation": location,
        "designation": designation,
        "currentEmployer": employer,
        "totalExperienceYears": total_experience,
        "usItExperienceYears": us_experience,
        "noticePeriodDays": notice_period,
        "primarySkills": skills[:20],
        "secondarySkills": [],
        "certifications": [],
        "workAuthType": "",
        "h1bStatus": "",
        "stampingStatus": "",
        "h1bValidityDate": "",
        "stampingConsularPost": "",
        "i94ValidityDate": "",
        "openToRelocate": False,
        "linkedInUrl": linkedin_match.group(0).rstrip(".,)") if linkedin_match else "",
        "targetClient": "",
        "requisitionId": "",
        "targetRole": designation,
        "expectedRateUsdPerHour": None,
        "resumeFileName": original_name,
        "resumeFileSize": f"{len(content)} bytes",
        "text": text,
    }
