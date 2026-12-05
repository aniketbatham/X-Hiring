"""Tests for M4 validated PDF resume extraction."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.main import app
from app.services.pdf_extractor import MAX_PDF_BYTES

client = TestClient(app)
SAMPLE_PDF_PATH = Path(__file__).resolve().parents[1] / "samples" / "sample_resume.pdf"


def _build_pdf(pages_lines: list[list[str]]) -> bytes:
    """Build a minimal valid in-memory PDF with optional text lines per page."""
    font_obj_id = 3
    page_ids: list[int] = []
    extra_objs: list[bytes] = []
    next_id = 4

    for lines in pages_lines:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_ids.append(page_id)
        if lines:
            commands = ["BT", "/F1 12 Tf", "50 750 Td"]
            for idx, line in enumerate(lines):
                safe = line.replace("(", "\\(").replace(")", "\\)")
                commands.append(f"({safe}) Tj" if idx == 0 else f"0 -18 Td ({safe}) Tj")
            commands.append("ET")
            stream = "\n".join(commands).encode("latin-1")
        else:
            stream = b""

        page_obj = (
            f"{page_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Contents {content_id} 0 R /Resources << /Font << /F1 {font_obj_id} 0 R >> >> >> endobj\n"
        ).encode("latin-1")
        content_obj = (
            f"{content_id} 0 obj << /Length {len(stream)} >> stream\n".encode("latin-1")
            + stream
            + b"\nendstream endobj\n"
        )
        extra_objs.extend([page_obj, content_obj])

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        f"2 0 obj << /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >> endobj\n".encode("latin-1"),
        b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        *extra_objs,
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets: list[int] = []
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(
        f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(out)


def test_extract_sample_pdf_and_match_end_to_end() -> None:
    pdf_bytes = SAMPLE_PDF_PATH.read_bytes()
    response = client.post(
        "/resume/extract",
        files={"file": ("sample_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["filename"] == "sample_resume.pdf"
    assert payload["page_count"] == 1
    assert "Python" in payload["extracted_text"]
    assert "SQL" in payload["extracted_text"]

    # Extracted text works directly with the existing M1 matcher
    match_resp = client.post(
        "/match",
        json={
            "resume_text": payload["extracted_text"],
            "job_description": "Required skills: Python, SQL, Excel, AWS, Kubernetes",
        },
    )
    assert match_resp.status_code == 200
    assert match_resp.json()["score"] == 60.0


def test_extract_rejects_non_pdf_extension_and_content_type() -> None:
    response = client.post(
        "/resume/extract",
        files={"file": ("resume.txt", b"Python and SQL", "text/plain")},
    )
    assert response.status_code == 400
    assert "pdf" in response.json()["detail"].lower()


def test_extract_rejects_disguised_non_pdf_bytes() -> None:
    response = client.post(
        "/resume/extract",
        files={"file": ("fake.pdf", b"Not actually a PDF", "application/pdf")},
    )
    assert response.status_code == 400
    assert "signature" in response.json()["detail"].lower()


def test_extract_rejects_empty_file() -> None:
    response = client.post(
        "/resume/extract",
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_extract_rejects_oversized_pdf() -> None:
    oversized = b"%PDF-1.4\n" + (b"0" * MAX_PDF_BYTES)
    response = client.post(
        "/resume/extract",
        files={"file": ("big.pdf", oversized, "application/pdf")},
    )
    assert response.status_code == 413
    assert "5 mb" in response.json()["detail"].lower()


def test_extract_rejects_more_than_20_pages() -> None:
    pdf_21_pages = _build_pdf([[f"Page {i} Python"] for i in range(1, 22)])
    response = client.post(
        "/resume/extract",
        files={"file": ("long.pdf", pdf_21_pages, "application/pdf")},
    )
    assert response.status_code == 422
    assert "20-page limit" in response.json()["detail"].lower()


def test_extract_rejects_corrupt_pdf() -> None:
    response = client.post(
        "/resume/extract",
        files={"file": ("corrupt.pdf", b"%PDF-1.4\n%%broken-content", "application/pdf")},
    )
    assert response.status_code == 422
    assert "corrupt" in response.json()["detail"].lower()


def test_extract_rejects_encrypted_pdf() -> None:
    writer = PdfWriter()
    writer.append(io.BytesIO(SAMPLE_PDF_PATH.read_bytes()))
    writer.encrypt("secret-password")
    buf = io.BytesIO()
    writer.write(buf)

    response = client.post(
        "/resume/extract",
        files={"file": ("locked.pdf", buf.getvalue(), "application/pdf")},
    )
    assert response.status_code == 422
    assert "encrypted" in response.json()["detail"].lower()


def test_extract_rejects_empty_or_scanned_pdf_without_ocr() -> None:
    blank_pdf = _build_pdf([[]])
    response = client.post(
        "/resume/extract",
        files={"file": ("scanned.pdf", blank_pdf, "application/pdf")},
    )
    assert response.status_code == 422
    detail = response.json()["detail"].lower()
    assert "no embedded text" in detail
    assert "ocr is not supported" in detail


def test_extract_does_not_retain_uploads_on_disk() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    assert not (backend_root / "uploads").exists()
    assert not (backend_root.parent / "uploads").exists()
