"""Schemas for PDF resume text extraction."""

from __future__ import annotations

from pydantic import BaseModel


class ResumeExtractResponse(BaseModel):
    """Response payload for extracted resume text."""

    filename: str
    page_count: int
    extracted_text: str
