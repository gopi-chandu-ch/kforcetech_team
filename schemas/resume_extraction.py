from typing import Any, Literal

from pydantic import BaseModel


class ResumeFieldExtraction(BaseModel):
    field_name: str
    value: Any | None
    confidence: Literal["high", "medium", "low", "none"]
    source_text: str | None
    section: str | None
    status: Literal["Extracted", "Needs Review", "Not Found"]


class ResumeExtractionResponse(BaseModel):
    filename: str
    file_type: Literal["pdf", "docx"]
    page_count: int | None
    is_scanned: bool
    fields: dict[str, ResumeFieldExtraction]
    warnings: list[str]
