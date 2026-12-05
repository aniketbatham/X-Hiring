"""In-memory PDF validation and text extraction using pypdf (no OCR, no disk retention)."""

from __future__ import annotations

import io
from pathlib import Path

from pypdf import PdfReader

MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_PDF_PAGES = 20
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
}


class PdfExtractionError(Exception):
    """Structured error raised when PDF validation or extraction fails."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def extract_text_from_pdf(
    data: bytes,
    filename: str | None = None,
    content_type: str | None = None,
) -> tuple[int, str]:
    """Validate PDF bytes and extract embedded text in memory.

    Returns (page_count, extracted_text). Raises PdfExtractionError on invalid,
    oversized, corrupt, encrypted, >20-page, or empty/scanned PDFs.
    """
    if filename:
        suffix = Path(filename).suffix.lower()
        if suffix and suffix != ".pdf":
            raise PdfExtractionError(400, "Invalid file type. Only .pdf files are supported.")

    normalized_ct = (content_type or "").split(";")[0].strip().lower()
    if normalized_ct and normalized_ct not in ALLOWED_CONTENT_TYPES:
        raise PdfExtractionError(
            400,
            "Invalid content type. Please upload a valid PDF document (application/pdf).",
        )

    if not data:
        raise PdfExtractionError(400, "Uploaded PDF file is empty.")

    if len(data) > MAX_PDF_BYTES:
        raise PdfExtractionError(413, "PDF file exceeds the 5 MB maximum size limit.")

    if not data.lstrip().startswith(b"%PDF-"):
        raise PdfExtractionError(
            400,
            "Invalid PDF content: file does not start with a valid PDF signature.",
        )

    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            raise PdfExtractionError(
                422,
                "Encrypted or password-protected PDFs are not supported. Please upload an unlocked PDF.",
            )
        page_count = len(reader.pages)
    except PdfExtractionError:
        raise
    except Exception as exc:
        raise PdfExtractionError(
            422,
            "Unable to read PDF: the file appears corrupt or malformed.",
        ) from exc

    if page_count == 0:
        raise PdfExtractionError(422, "PDF contains zero pages.")

    if page_count > MAX_PDF_PAGES:
        raise PdfExtractionError(
            422,
            f"PDF has {page_count} pages, exceeding the {MAX_PDF_PAGES}-page limit.",
        )

    page_texts: list[str] = []
    try:
        for page in reader.pages:
            text = (page.extract_text() or "").strip()
            if text:
                page_texts.append(text)
    except Exception as exc:
        raise PdfExtractionError(
            422,
            "Unable to extract text from PDF: the file may be corrupt.",
        ) from exc

    extracted_text = "\n\n".join(page_texts).strip()
    if not extracted_text:
        raise PdfExtractionError(
            422,
            "No embedded text found in PDF. It may be empty or a scanned image; "
            "OCR is not supported, so please paste your resume text manually.",
        )

    return page_count, extracted_text
