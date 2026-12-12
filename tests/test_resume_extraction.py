import asyncio
import base64
from io import BytesIO

import pymupdf as fitz
import pytest
from docx import Document
from fastapi import HTTPException, UploadFile

from routers.resume_extraction import extract_uploaded_resume
from schemas.resume_extraction import ResumeExtractionResponse
from services.resume_extraction import ResumeExtractionError, extract_resume


def _pdf(pages):
    document = fitz.open()
    for text in pages:
        page = document.new_page()
        page.insert_text((72, 72), text)
    contents = document.tobytes()
    document.close()
    return contents


def _docx(paragraphs):
    document = Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    contents = BytesIO()
    document.save(contents)
    return contents.getvalue()


def _value(result, field_name):
    return result["fields"][field_name]["value"]


def test_extracts_labeled_fields_and_employment_from_multipage_pdf():
    contents = _pdf([
        "Maya Iyer\n"
        "maya.iyer@example.com | +1 (415) 555-2671\n"
        "https://www.linkedin.com/in/maya-iyer\n"
        "Current Location: Bengaluru, India\n"
        "Preferred Location: Pune, India\n"
        "Total Experience: 8 years\n"
        "Relevant Experience: 5 years\n"
        "Technical Skills\n"
        "Python | FastAPI | PostgreSQL\n"
        "Professional Experience\n"
        "Senior Backend Engineer at Current Systems | Jan 2022 - Present",
        "Software Developer at Past Labs | Jun 2018 - Dec 2021\n"
        "Education\n"
        "B.Tech Computer Science, North Star University, 2018",
    ])

    result = extract_resume(contents, ".pdf")

    assert result["page_count"] == 2
    assert _value(result, "candidate_name") == "Maya Iyer"
    assert _value(result, "email") == "maya.iyer@example.com"
    assert _value(result, "phone") == "+1 (415) 555-2671"
    assert _value(result, "linkedin_url") == "https://www.linkedin.com/in/maya-iyer"
    assert _value(result, "current_location") == "Bengaluru, India"
    assert _value(result, "preferred_location") == "Pune, India"
    assert _value(result, "technical_skills") == [
        "Python",
        "FastAPI",
        "PostgreSQL",
    ]
    assert _value(result, "total_experience") == "8 years"
    assert _value(result, "relevant_experience") == "5 years"
    assert _value(result, "current_company") == "Current Systems"
    assert _value(result, "current_designation") == "Senior Backend Engineer"
    assert _value(result, "previous_companies") == ["Past Labs"]
    assert _value(result, "previous_designations") == ["Software Developer"]
    assert _value(result, "college_university") == ["North Star University"]
    assert _value(result, "graduation_year") == ["2018"]
    assert result["fields"]["email"]["confidence"] == "high"
    assert result["fields"]["email"]["source_text"] == (
        "maya.iyer@example.com | +1 (415) 555-2671"
    )
    assert result["fields"]["email"]["status"] == "Extracted"


def test_extracts_docx_and_does_not_infer_unlabeled_location_or_skills():
    contents = _docx([
        "Ravi Shah",
        "ravi.shah@example.com",
        "Location: Chennai, India",
        "Experience",
        "Data Analyst at Sample Analytics | Mar 2020 - Present",
        "Skills",
        "SQL, Tableau, Python",
        "Education",
        "M.Sc. Statistics, Example College, 2019",
    ])

    result = extract_resume(contents, ".docx")

    assert result["file_type"] == "docx"
    assert result["page_count"] is None
    assert _value(result, "candidate_name") == "Ravi Shah"
    assert _value(result, "current_location") == "Chennai, India"
    assert _value(result, "current_company") == "Sample Analytics"
    assert _value(result, "technical_skills") == ["SQL", "Tableau", "Python"]
    assert _value(result, "college_university") == ["Example College"]


def test_missing_information_is_null_not_fabricated():
    result = extract_resume(_docx(["Candidate Resume", "Open to relocation"]), ".docx")

    assert _value(result, "candidate_name") is None
    assert _value(result, "email") is None
    assert _value(result, "phone") is None
    assert _value(result, "current_company") is None
    assert _value(result, "technical_skills") is None
    assert result["fields"]["email"]["status"] == "Not Found"
    assert result["fields"]["email"]["confidence"] == "none"


def test_ignores_reference_contacts_and_non_skill_sections():
    contents = _docx([
        "Candidate Name: Jordan Lee",
        "Skills",
        "Python, SQL",
        "Awards",
        "Outstanding Python Research",
        "References",
        "Taylor Example, taylor@example.org, +1 415 555 0199",
    ])

    result = extract_resume(contents, ".docx")

    assert _value(result, "candidate_name") == "Jordan Lee"
    assert _value(result, "email") is None
    assert _value(result, "phone") is None
    assert _value(result, "technical_skills") == ["Python", "SQL"]


def test_summary_experience_preserves_plus_and_education_year_range():
    contents = _docx([
        "Priya Nair",
        "Professional Summary",
        "Experienced engineer with 7+ years of experience.",
        "Education",
        "B.Sc. Computer Science, Example University, 2014 - 2018",
    ])

    result = extract_resume(contents, ".docx")

    assert _value(result, "total_experience") == "7+ years"
    assert _value(result, "graduation_year") == ["2018"]


def test_consecutive_uploads_do_not_share_extracted_fields():
    first = extract_resume(
        _docx(["Nina Patel", "nina@example.com", "Skills", "Go, Redis"]),
        ".docx",
    )
    second = extract_resume(
        _docx(["Omar Reed", "omar@example.com", "Skills", "Rust, SQLite"]),
        ".docx",
    )

    assert _value(first, "candidate_name") == "Nina Patel"
    assert _value(first, "email") == "nina@example.com"
    assert _value(first, "technical_skills") == ["Go", "Redis"]
    assert _value(second, "candidate_name") == "Omar Reed"
    assert _value(second, "email") == "omar@example.com"
    assert _value(second, "technical_skills") == ["Rust", "SQLite"]


def test_scanned_pdf_is_reported_without_claiming_ocr():
    pixel_png = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
        "/x8AAwMCAO+/p9sAAAAASUVORK5CYII="
    )
    document = fitz.open()
    page = document.new_page()
    page.insert_image(page.rect, stream=pixel_png)
    contents = document.tobytes()
    document.close()

    with pytest.raises(ResumeExtractionError, match="Scanned PDF detected"):
        extract_resume(contents, ".pdf")


def test_extract_endpoint_returns_reviewable_values_and_rejects_empty_text_pdf():
    async def run(contents, filename):
        return await extract_uploaded_resume(
            UploadFile(
                filename=filename,
                file=BytesIO(contents),
                headers={
                    "content-type": (
                        "application/pdf"
                        if filename.endswith(".pdf")
                        else "application/vnd.openxmlformats-officedocument."
                        "wordprocessingml.document"
                    )
                },
            )
        )

    response = asyncio.run(
        run(_pdf(["Leah Chen\nleah@example.com"]), "leah.pdf")
    )
    assert response["filename"] == "leah.pdf"
    assert response["fields"]["candidate_name"]["value"] == "Leah Chen"
    ResumeExtractionResponse.model_validate(response)

    with pytest.raises(HTTPException) as raised:
        asyncio.run(run(_pdf([""]), "empty.pdf"))
    assert raised.value.status_code == 422
    assert "no readable text" in raised.value.detail
