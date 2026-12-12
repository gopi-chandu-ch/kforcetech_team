from __future__ import annotations

import re
from collections.abc import Iterable
from io import BytesIO
from typing import Any, Literal
from zipfile import BadZipFile


Confidence = Literal["high", "medium", "low", "none"]
ExtractionStatus = Literal["Extracted", "Needs Review", "Not Found"]

FIELD_NAMES = (
    "candidate_name",
    "email",
    "phone",
    "linkedin_url",
    "technical_skills",
    "total_experience",
    "relevant_experience",
    "current_company",
    "previous_companies",
    "current_designation",
    "previous_designations",
    "current_location",
    "preferred_location",
    "education",
    "college_university",
    "graduation_year",
)

SECTION_NAMES = {
    "skills": "skills",
    "technical skills": "skills",
    "core skills": "skills",
    "key skills": "skills",
    "technologies": "skills",
    "technical proficiencies": "skills",
    "experience": "experience",
    "work experience": "experience",
    "professional experience": "experience",
    "employment history": "experience",
    "work history": "experience",
    "career history": "experience",
    "education": "education",
    "educational qualifications": "education",
    "academic background": "education",
    "certifications": "certifications",
    "certificates": "certifications",
    "summary": "summary",
    "professional summary": "summary",
    "profile": "summary",
    "objective": "summary",
    "projects": "projects",
    "contact": "contact",
    "personal details": "contact",
    "awards": "other",
    "achievements": "other",
    "publications": "other",
    "languages": "other",
    "interests": "other",
    "hobbies": "other",
    "references": "other",
    "volunteer experience": "other",
    "additional information": "other",
    "additional details": "other",
    "personal information": "contact",
}

_EMAIL_RE = re.compile(
    r"(?<![\w.+-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])",
    re.IGNORECASE,
)
_URL_RE = re.compile(r"https?://[^\s<>]+|www\.[^\s<>]+", re.IGNORECASE)
_PHONE_RE = re.compile(r"(?<!\w)\+?[\d(][\d\s().-]{7,}\d(?!\w)")
_EXPERIENCE_RE = re.compile(
    r"(?P<value>\d+(?:\.\d+)?\s*\+?\s*(?:years?|yrs?))"
    r"(?:\s+of)?\s+(?:total\s+)?experience",
    re.IGNORECASE,
)
_DIRECT_EXPERIENCE_RE = re.compile(
    r"^\s*(?P<label>total|overall|relevant)\s+experience\s*[:\-]\s*"
    r"(?P<value>\d+(?:\.\d+)?\s*\+?\s*(?:years?|yrs?)?)\s*$",
    re.IGNORECASE,
)
_CURRENT_LABELS = {
    "current company": "current_company",
    "present company": "current_company",
    "current employer": "current_company",
    "present employer": "current_company",
    "current designation": "current_designation",
    "current title": "current_designation",
    "current role": "current_designation",
    "designation": "current_designation",
    "job title": "current_designation",
    "current location": "current_location",
    "present location": "current_location",
    "preferred location": "preferred_location",
    "linkedin": "linkedin_url",
    "linkedin url": "linkedin_url",
    "linkedin profile": "linkedin_url",
}
_NAME_EXCLUSIONS = {
    "resume",
    "curriculum vitae",
    "professional summary",
    "summary",
    "profile",
    "contact",
    "experience",
    "education",
    "skills",
    "technical skills",
    "references",
}
_ROLE_WORDS = {
    "analyst",
    "architect",
    "consultant",
    "developer",
    "director",
    "engineer",
    "executive",
    "lead",
    "manager",
    "officer",
    "president",
    "specialist",
    "supervisor",
}
_INSTITUTION_RE = re.compile(
    r"\b(?:university|college|institute|school|IIT|NIT)\b", re.IGNORECASE
)
_YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")
_UNAVAILABLE_VALUES = {
    "n/a",
    "na",
    "none",
    "not available",
    "not disclosed",
    "not found",
    "unknown",
}
class ResumeExtractionError(ValueError):
    pass


def _read_pdf(contents: bytes) -> tuple[str, int, bool]:
    try:
        import pymupdf
    except ImportError as exc:
        raise ResumeExtractionError(
            "PDF extraction is unavailable because PyMuPDF is not installed."
        ) from exc

    try:
        document = pymupdf.open(stream=contents, filetype="pdf")
        with document:
            if document.needs_pass:
                raise ResumeExtractionError("The PDF is password-protected.")
            page_texts = [page.get_text("text", sort=True) for page in document]
            text = "\n\f\n".join(page_texts)
            page_count = len(document)
            has_images = any(page.get_images() for page in document)
    except ResumeExtractionError:
        raise
    except (pymupdf.FileDataError, RuntimeError) as exc:
        raise ResumeExtractionError("The PDF could not be opened or read.") from exc

    scanned = has_images and len(text.strip()) < 100
    if not text.strip():
        if scanned:
            raise ResumeExtractionError(
                "Scanned PDF detected, but OCR is not configured. "
                "Upload a text-based PDF or DOCX."
            )
        raise ResumeExtractionError(
            "The PDF contains no readable text to extract."
        )
    return text, page_count, scanned


def _read_docx(contents: bytes) -> str:
    try:
        from docx import Document
        from docx.opc.exceptions import PackageNotFoundError
    except ImportError as exc:
        raise ResumeExtractionError(
            "DOCX extraction is unavailable because python-docx is not installed."
        ) from exc

    try:
        document = Document(BytesIO(contents))
    except (BadZipFile, KeyError, PackageNotFoundError, ValueError) as exc:
        raise ResumeExtractionError("The DOCX document could not be opened.") from exc

    text_blocks: list[str] = []
    for block in document.iter_inner_content():
        if hasattr(block, "rows"):
            for row in block.rows:
                text_blocks.append(" | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                ))
        else:
            paragraph = block.text.strip()
            if paragraph:
                text_blocks.append(paragraph)
    for section in document.sections:
        for paragraph in (*section.header.paragraphs, *section.footer.paragraphs):
            if paragraph.text.strip():
                text_blocks.append(paragraph.text.strip())

    text = "\n".join(text_blocks)
    if not text.strip():
        raise ResumeExtractionError(
            "The DOCX document contains no readable text to extract."
        )
    return text


def _get_text(contents: bytes, extension: str) -> tuple[str, int | None, bool]:
    if extension == ".pdf":
        return _read_pdf(contents)
    if extension == ".docx":
        return _read_docx(contents), None, False
    raise ResumeExtractionError("Only PDF and DOCX resumes can be extracted.")


def _clean_line(value: str) -> str:
    return re.sub(r"\s+", " ", value.replace("\u00a0", " ")).strip(" \t|•-")


def _section_for_heading(line: str) -> str | None:
    heading = re.sub(r"[:\s]+$", "", line.strip()).casefold()
    return SECTION_NAMES.get(heading)


def _lines_with_sections(text: str) -> list[tuple[str, str]]:
    current_section = "header"
    result: list[tuple[str, str]] = []
    for raw_line in text.replace("\r", "\n").splitlines():
        line = _clean_line(raw_line)
        if not line:
            continue
        heading_section = _section_for_heading(line)
        if heading_section:
            current_section = heading_section
            continue
        result.append((line, current_section))
    return result


def _field(
    field_name: str,
    value: Any = None,
    confidence: Confidence = "none",
    source_text: str | None = None,
    section: str | None = None,
) -> dict[str, Any]:
    status: ExtractionStatus
    if value is None:
        status = "Not Found"
    elif confidence == "high":
        status = "Extracted"
    else:
        status = "Needs Review"
    return {
        "field_name": field_name,
        "value": value,
        "confidence": confidence,
        "source_text": source_text,
        "section": section,
        "status": status,
    }


def _extract_labeled_value(
    lines: Iterable[tuple[str, str]],
    labels: dict[str, str],
    target: str,
    allowed_sections: set[str] | None = None,
) -> tuple[str, str, str] | None:
    for line, section in lines:
        match = re.match(r"^\s*([^:]{2,40})\s*:\s*(.+?)\s*$", line)
        if not match:
            continue
        label = match.group(1).casefold().strip()
        if (
            labels.get(label) == target
            and (allowed_sections is None or section in allowed_sections)
        ):
            value = _clean_line(match.group(2))
            if value.casefold() not in _UNAVAILABLE_VALUES:
                return value, line, section
    return None


def _name_candidate(lines: list[tuple[str, str]]) -> tuple[str, str] | None:
    non_name_words = {
        "candidate",
        "curriculum",
        "resume",
        "relocation",
        "seeking",
        "to",
        "open",
        "available",
        "immediately",
        "profile",
    }
    lowercase_name_particles = {"da", "de", "del", "der", "di", "la", "van", "von"}
    for line, section in lines[:12]:
        if section not in {"header", "contact"}:
            continue
        if _EMAIL_RE.search(line) or _URL_RE.search(line) or _PHONE_RE.search(line):
            continue
        name = re.sub(
            r"^\s*(?:(?:candidate\s+)?name|candidate)\s*:\s*",
            "",
            line,
            flags=re.I,
        )
        name = _clean_line(name)
        normalized = name.casefold().rstrip(":")
        words = re.findall(r"[^\W\d_]+(?:[-'][^\W\d_]+)*", name, re.UNICODE)
        if normalized in _NAME_EXCLUSIONS or not 2 <= len(words) <= 5:
            continue
        if any(word.casefold() in non_name_words for word in words):
            continue
        if not (
            all(word.isupper() for word in words)
            or all(
                word[0].isupper() or word.casefold() in lowercase_name_particles
                for word in words
            )
        ):
            continue
        if any(word.casefold() in _ROLE_WORDS for word in words):
            continue
        if len("".join(words)) < 4:
            continue
        return name, line
    return None


def _split_list(value: str) -> list[str]:
    category, separator, remainder = value.partition(":")
    if separator and category.casefold().strip() in {
        "cloud",
        "databases",
        "frameworks",
        "languages",
        "operating systems",
        "platforms",
        "programming",
        "programming languages",
        "tools",
        "web technologies",
    }:
        value = remainder
    return [
        item
        for item in (
            _clean_line(part)
            for part in re.split(r"[,;|•\n]", value)
        )
        if item and item.casefold() not in _UNAVAILABLE_VALUES
    ]


def _extract_employment(
    lines: list[tuple[str, str]],
) -> tuple[list[tuple[str, str, str, bool, bool]], list[str]]:
    entries: list[tuple[str, str, str, bool, bool]] = []
    for line, section in lines:
        if section != "experience":
            continue
        match = re.match(
            r"^\s*(?P<title>[^|—–]+?)\s+(?:at|@)\s+"
            r"(?P<company>[^|]+?)(?:\s*[|,]\s*(?P<dates>.*))?$",
            line,
            re.IGNORECASE,
        )
        if not match:
            continue
        title = _clean_line(match.group("title"))
        company = _clean_line(match.group("company"))
        dates = _clean_line(match.group("dates") or "")
        current = bool(
            re.search(r"\b(present|current|now)\b", dates, re.IGNORECASE)
        )
        previous = not current and bool(_YEAR_RE.search(dates))
        entries.append((title, company, line, current, previous))
    return entries, [line for line, section in lines if section == "experience"]


def _extract_fields(text: str) -> dict[str, dict[str, Any]]:
    lines = _lines_with_sections(text)
    fields = {
        name: _field(name)
        for name in FIELD_NAMES
    }

    name = _name_candidate(lines)
    if name:
        fields["candidate_name"] = _field(
            "candidate_name", name[0], "medium", name[1], "header"
        )

    for line, section in lines:
        contact_section = section in {"header", "contact"}
        email_is_labeled = bool(
            re.match(r"^\s*(?:e-?mail(?:\s+(?:address|id))?)\s*:", line, re.I)
        )
        email_match = (
            _EMAIL_RE.search(line)
            if contact_section or email_is_labeled
            else None
        )
        if email_match and fields["email"]["value"] is None:
            fields["email"] = _field(
                "email", email_match.group(0).rstrip(".,;"), "high", line, section
            )
        if fields["phone"]["value"] is None:
            phone_match = _PHONE_RE.search(line)
            if phone_match:
                digits = re.sub(r"\D", "", phone_match.group(0))
                has_phone_label = bool(
                    re.search(r"\b(phone|mobile|telephone|tel)\b", line, re.I)
                )
                if (
                    10 <= len(digits) <= 15
                    and (contact_section or has_phone_label)
                ):
                    fields["phone"] = _field(
                        "phone", phone_match.group(0).strip(), "high", line, section
                    )
        linkedin_is_labeled = bool(
            re.match(r"^\s*linkedin(?:\s+(?:url|profile))?\s*:", line, re.I)
        )
        linkedin = (
            re.search(
                r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s,;|]+",
                line,
                re.IGNORECASE,
            )
            if contact_section or linkedin_is_labeled
            else None
        )
        if linkedin and fields["linkedin_url"]["value"] is None:
            fields["linkedin_url"] = _field(
                "linkedin_url",
                linkedin.group(0).rstrip(".,;"),
                "high",
                line,
                section,
            )

    labeled_fields = (
        ("current_company", "current_company"),
        ("current_designation", "current_designation"),
        ("preferred_location", "preferred_location"),
        ("linkedin_url", "linkedin_url"),
    )
    for field_name, label_target in labeled_fields:
        labeled = _extract_labeled_value(lines, _CURRENT_LABELS, label_target)
        if labeled:
            value, source, section = labeled
            if field_name == "linkedin_url":
                match = re.search(
                    r"(?:https?://)?(?:www\.)?linkedin\.com/[^\s,;|]+",
                    value,
                    re.IGNORECASE,
                )
                if not match:
                    continue
                value = match.group(0).rstrip(".,;")
            fields[field_name] = _field(
                field_name, value, "high", source, section
            )

    current_location = _extract_labeled_value(
        lines,
        {
            "current location": "current_location",
            "present location": "current_location",
        },
        "current_location",
    ) or _extract_labeled_value(
        lines,
        {"location": "current_location"},
        "current_location",
        {"header", "contact"},
    )
    if current_location:
        confidence: Confidence = (
            "medium"
            if re.match(r"^\s*location\s*:", current_location[1], re.I)
            else "high"
        )
        fields["current_location"] = _field(
            "current_location",
            current_location[0],
            confidence,
            current_location[1],
            current_location[2],
        )

    total_direct = _extract_labeled_value(
        lines, {"total experience": "total"}, "total"
    ) or _extract_labeled_value(
        lines, {"overall experience": "total"}, "total"
    )
    relevant_direct = _extract_labeled_value(
        lines, {"relevant experience": "relevant"}, "relevant"
    )
    if total_direct:
        fields["total_experience"] = _field(
            "total_experience", total_direct[0], "high", total_direct[1], total_direct[2]
        )
    if relevant_direct:
        fields["relevant_experience"] = _field(
            "relevant_experience",
            relevant_direct[0],
            "high",
            relevant_direct[1],
            relevant_direct[2],
        )
    for line, section in lines:
        direct = _DIRECT_EXPERIENCE_RE.match(line)
        if direct:
            field_name = (
                "relevant_experience"
                if direct.group("label").casefold() == "relevant"
                else "total_experience"
            )
            if fields[field_name]["value"] is None:
                fields[field_name] = _field(
                    field_name,
                    _clean_line(direct.group("value")),
                    "high",
                    line,
                    section,
                )
        elif (
            fields["total_experience"]["value"] is None
            and section in {"header", "contact", "summary", "experience"}
        ):
            match = _EXPERIENCE_RE.search(line)
            if match:
                fields["total_experience"] = _field(
                    "total_experience",
                    _clean_line(match.group("value")),
                    "medium",
                    line,
                    section,
                )

    skills_lines = [
        (line, section)
        for line, section in lines
        if section == "skills"
    ]
    inline_skills = [
        (line, section)
        for line, section in lines
        if re.match(
            r"^\s*(?:technical\s+)?skills?\s*:\s*.+$",
            line,
            re.IGNORECASE,
        )
    ]
    if skills_lines or inline_skills:
        values: list[str] = []
        sources: list[str] = []
        for line, _ in skills_lines:
            values.extend(_split_list(line))
            sources.append(line)
        for line, _ in inline_skills:
            skills = re.sub(
                r"^\s*(?:technical\s+)?skills?\s*:\s*",
                "",
                line,
                flags=re.IGNORECASE,
            )
            values.extend(_split_list(skills))
            sources.append(line)
        values = list(dict.fromkeys(values))
        if values:
            fields["technical_skills"] = _field(
                "technical_skills",
                values,
                "high",
                "\n".join(sources),
                "skills",
            )

    entries, experience_lines = _extract_employment(lines)
    if fields["current_company"]["value"] is None:
        current = next((entry for entry in entries if entry[3]), None)
        if current:
            fields["current_company"] = _field(
                "current_company", current[1], "medium", current[2], "experience"
            )
    if fields["current_designation"]["value"] is None:
        current = next((entry for entry in entries if entry[3]), None)
        if current:
            fields["current_designation"] = _field(
                "current_designation", current[0], "medium", current[2], "experience"
            )
    previous_entries = [entry for entry in entries if entry[4]]
    if previous_entries:
        fields["previous_companies"] = _field(
            "previous_companies",
            list(dict.fromkeys(entry[1] for entry in previous_entries)),
            "medium",
            "\n".join(entry[2] for entry in previous_entries),
            "experience",
        )
        fields["previous_designations"] = _field(
            "previous_designations",
            list(dict.fromkeys(entry[0] for entry in previous_entries)),
            "medium",
            "\n".join(entry[2] for entry in previous_entries),
            "experience",
        )
    for line in experience_lines:
        company_match = re.match(
            r"^\s*(?:previous\s+companies|previous employers)\s*:\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        title_match = re.match(
            r"^\s*(?:previous\s+designations|previous titles)\s*:\s*(.+)$",
            line,
            re.IGNORECASE,
        )
        if company_match:
            fields["previous_companies"] = _field(
                "previous_companies",
                _split_list(company_match.group(1)),
                "high",
                line,
                "experience",
            )
        if title_match:
            fields["previous_designations"] = _field(
                "previous_designations",
                _split_list(title_match.group(1)),
                "high",
                line,
                "experience",
            )

    education_lines = [
        (line, section)
        for line, section in lines
        if section == "education"
    ]
    if education_lines:
        education_values = [line for line, _ in education_lines]
        fields["education"] = _field(
            "education",
            education_values,
            "high",
            "\n".join(education_values),
            "education",
        )
        institutions = [
            part.strip()
            for line in education_values
            for part in re.split(r"[,;|]", line)
            if _INSTITUTION_RE.search(part)
        ]
        if institutions:
            fields["college_university"] = _field(
                "college_university",
                list(dict.fromkeys(institutions)),
                "medium",
                "\n".join(
                    line
                    for line in education_values
                    if _INSTITUTION_RE.search(line)
                ),
                "education",
            )
        years = []
        for line in education_values:
            years_on_line = _YEAR_RE.findall(line)
            if years_on_line:
                years.append(years_on_line[-1])
        if years:
            fields["graduation_year"] = _field(
                "graduation_year",
                list(dict.fromkeys(years)),
                "medium",
                "\n".join(
                    line for line in education_values if _YEAR_RE.search(line)
                ),
                "education",
            )

    return fields


def extract_resume(
    contents: bytes,
    extension: str,
) -> dict[str, Any]:
    text, page_count, scanned = _get_text(contents, extension)
    fields = _extract_fields(text)
    return {
        "file_type": extension.lstrip("."),
        "page_count": page_count,
        "is_scanned": scanned,
        "fields": fields,
        "warnings": (
            ["PDF has little machine-readable text; review extraction carefully."]
            if scanned
            else []
        ),
    }
