"""Tests for M4 validated in-memory PDF extraction."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from pypdf import PdfWriter

from app.main import app

client = TestClient(app)


def _blank_pdf_bytes(num_pages: int = 1, encrypt: bool = False) -> bytes:
    writer = PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=612, height=792)
    if encrypt:
        writer.encrypt("secret")
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def test_extract_synthetic_text_pdf() -> None:
    sample_path = Path(__file__).resolve().parent.parent / "samples" / "sample_resume.pdf"
    pdf_bytes = sample_path.read_bytes()

    resp = client.post(
        "/resume/extract",
        files={"file": ("sample_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["filename"] == "sample_resume.pdf"
    assert data["page_count"] == 1
    assert "Python" in data["extracted_text"]
    assert "SQL" in data["extracted_text"]
    assert data["char_count"] == len(data["extracted_text"])


def test_reject_non_pdf_and_corrupt_pdf() -> None:
    txt_resp = client.post(
        "/resume/extract",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert txt_resp.status_code == 422

    corrupt_resp = client.post(
        "/resume/extract",
        files={"file": ("bad.pdf", b"%PDF-1.4 corrupt bytes", "application/pdf")},
    )
    assert corrupt_resp.status_code == 422
    assert "corrupted" in corrupt_resp.json()["detail"].lower()


def test_reject_oversized_and_too_many_pages_pdf() -> None:
    oversized = b"%PDF-1.4\n" + b"0" * (5 * 1024 * 1024 + 10)
    size_resp = client.post(
        "/resume/extract",
        files={"file": ("huge.pdf", oversized, "application/pdf")},
    )
    assert size_resp.status_code == 422
    assert "5 mb" in size_resp.json()["detail"].lower()

    many_pages = _blank_pdf_bytes(num_pages=21)
    pages_resp = client.post(
        "/resume/extract",
        files={"file": ("long.pdf", many_pages, "application/pdf")},
    )
    assert pages_resp.status_code == 422
    assert "20-page" in pages_resp.json()["detail"].lower()


def test_reject_encrypted_and_scanned_empty_text_pdf() -> None:
    encrypted = _blank_pdf_bytes(num_pages=1, encrypt=True)
    enc_resp = client.post(
        "/resume/extract",
        files={"file": ("locked.pdf", encrypted, "application/pdf")},
    )
    assert enc_resp.status_code == 422
    assert "encrypted" in enc_resp.json()["detail"].lower()

    scanned = _blank_pdf_bytes(num_pages=1, encrypt=False)
    scanned_resp = client.post(
        "/resume/extract",
        files={"file": ("scanned.pdf", scanned, "application/pdf")},
    )
    assert scanned_resp.status_code == 422
    assert "ocr is disabled" in scanned_resp.json()["detail"].lower()
