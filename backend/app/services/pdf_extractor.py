"""Validated in-memory PDF text extraction using PyPDF (no OCR, no disk retention)."""

from __future__ import annotations

import io
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.schemas import PdfExtractResponse

MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PDF_PAGES = 20


class PdfValidationError(ValueError):
    """Raised when an uploaded PDF fails validation or contains no extractable text."""


def extract_text_from_pdf_bytes(
    content: bytes,
    filename: str = "resume.pdf",
    content_type: str | None = None,
) -> PdfExtractResponse:
    """Validate and extract embedded text from PDF bytes strictly in memory."""
    safe_name = filename.strip() or "resume.pdf"
    lower_name = safe_name.lower()

    if content_type and content_type not in {
        "application/pdf",
        "application/x-pdf",
        "application/octet-stream",
    }:
        raise PdfValidationError(
            f"Unsupported content type '{content_type}'. Please upload a PDF file."
        )

    if not lower_name.endswith(".pdf") and not content.startswith(b"%PDF-"):
        raise PdfValidationError("Uploaded file is not a valid PDF.")

    if not content:
        raise PdfValidationError("Uploaded PDF file is empty.")

    if len(content) > MAX_PDF_BYTES:
        raise PdfValidationError(
            f"PDF exceeds the {MAX_PDF_BYTES // (1024 * 1024)} MB size limit."
        )

    if not content.startswith(b"%PDF-"):
        raise PdfValidationError(
            "Invalid PDF header. File content does not appear to be a valid PDF."
        )

    try:
        reader = PdfReader(io.BytesIO(content))
    except PdfReadError as exc:
        raise PdfValidationError(
            "Unable to parse PDF file. It may be corrupted."
        ) from exc
    except Exception as exc:
        raise PdfValidationError(
            "Unable to parse PDF file. Please verify the file is a valid PDF."
        ) from exc

    if reader.is_encrypted:
        raise PdfValidationError(
            "Encrypted PDFs are not supported. Upload an unencrypted PDF or paste text."
        )

    page_count = len(reader.pages)
    if page_count == 0:
        raise PdfValidationError("PDF contains zero pages.")
    if page_count > MAX_PDF_PAGES:
        raise PdfValidationError(
            f"PDF has {page_count} pages, exceeding the {MAX_PDF_PAGES}-page limit."
        )

    page_texts: list[str] = []
    for page in reader.pages:
        try:
            text = page.extract_text() or ""
        except Exception as exc:
            raise PdfValidationError(
                "Failed to extract text from PDF pages; the PDF may be corrupted."
            ) from exc
        if text.strip():
            page_texts.append(text.strip())

    extracted = "\n\n".join(page_texts).strip()
    if not extracted:
        raise PdfValidationError(
            "No embedded text found in PDF. Scanned/image-only PDFs are not supported "
            "(OCR is disabled); please paste your resume text manually."
        )

    return PdfExtractResponse(
        filename=safe_name,
        page_count=page_count,
        char_count=len(extracted),
        extracted_text=extracted,
    )
