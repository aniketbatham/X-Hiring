"""Resume PDF upload and text extraction router."""

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.resume import ResumeExtractResponse
from app.services.pdf_extractor import (
    MAX_PDF_BYTES,
    PdfExtractionError,
    extract_text_from_pdf,
)

router = APIRouter(tags=["resume"])


@router.post("/resume/extract", response_model=ResumeExtractResponse)
async def post_resume_extract(file: UploadFile = File(...)) -> ResumeExtractResponse:
    """Validate and extract embedded text from a resume PDF without retaining the file."""
    data = await file.read(MAX_PDF_BYTES + 1)
    try:
        page_count, extracted_text = extract_text_from_pdf(
            data=data,
            filename=file.filename,
            content_type=file.content_type,
        )
    except PdfExtractionError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    finally:
        await file.close()

    return ResumeExtractResponse(
        filename=file.filename or "resume.pdf",
        page_count=page_count,
        extracted_text=extracted_text,
    )
