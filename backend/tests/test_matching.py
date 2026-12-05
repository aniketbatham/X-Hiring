"""Tests for M1 deterministic matching and API endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.matcher import compute_match
from app.services.skills import extract_skills

client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "hiretrack-ai"
    assert isinstance(data["ai_enabled"], bool)


def test_match_three_of_five_coverage() -> None:
    payload = {
        "resume_text": "Experienced with Python, SQL, Excel and Tableau.",
        "job_description": "Required skills: Python, SQL, Excel, AWS and Docker.",
    }
    resp = client.post("/match", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["score"] == 60.0
    assert data["status"] == "matched"
    assert data["mode"] == "standard"
    assert data["matched_skills"] == ["python", "sql", "excel"]
    assert data["missing_skills"] == ["aws", "docker"]
    assert data["required_skills"] == ["python", "sql", "excel", "aws", "docker"]
    assert "tableau" in data["candidate_skills"]


def test_match_handles_duplicates_case_and_aliases() -> None:
    payload = {
        "resume_text": "PYTHON, python3, py, PostgreSQL, psql, ReactJS, TypeScript, TS, ML",
        "job_description": (
            "Need Python, Postgres, React.js, ts, Machine Learning, and K8s."
        ),
    }
    resp = client.post("/match", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["required_skills"] == [
        "python",
        "postgresql",
        "react",
        "typescript",
        "machine_learning",
        "kubernetes",
    ]
    assert data["matched_skills"] == [
        "python",
        "postgresql",
        "react",
        "typescript",
        "machine_learning",
    ]
    assert data["missing_skills"] == ["kubernetes"]
    assert data["score"] == round(5 / 6 * 100, 2)


def test_match_zero_and_full_overlap() -> None:
    zero_resp = client.post(
        "/match",
        json={
            "resume_text": "Experienced in Tableau and Excel.",
            "job_description": "Looking for Python, Docker, and Kubernetes.",
        },
    )
    assert zero_resp.status_code == 200
    assert zero_resp.json()["score"] == 0.0
    assert zero_resp.json()["status"] == "matched"

    full_resp = client.post(
        "/match",
        json={
            "resume_text": "Python, Docker, Kubernetes",
            "job_description": "Required: Python, Docker, Kubernetes",
        },
    )
    assert full_resp.status_code == 200
    assert full_resp.json()["score"] == 100.0
    assert full_resp.json()["missing_skills"] == []


def test_match_empty_recognized_requirements_returns_null() -> None:
    resp = client.post(
        "/match",
        json={
            "resume_text": "Python, SQL, Docker",
            "job_description": "Must be a strong communicator and enthusiastic team player.",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["score"] is None
    assert data["status"] == "insufficient_information"
    assert data["required_skills"] == []


def test_match_invalid_input_returns_422() -> None:
    resp = client.post(
        "/match",
        json={"resume_text": "   ", "job_description": "Python"},
    )
    assert resp.status_code == 422


def test_boundary_awareness_prevents_java_in_javascript() -> None:
    skills = extract_skills("Built web UI with JavaScript and TypeScript.")
    assert "javascript" in skills
    assert "java" not in skills


def test_pure_compute_match_is_deterministic() -> None:
    res = compute_match(["Python", "SQL", "Python"], ["Python", "SQL", "AWS", "Docker"])
    assert res.score == 50.0
    assert res.matched_skills == ["python", "sql"]
    assert res.missing_skills == ["aws", "docker"]
