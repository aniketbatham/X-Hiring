"""Tests for M1 deterministic matching and FastAPI endpoints."""

from fastapi.testclient import TestClient

from app.core.matcher import compute_standard_match
from app.core.skills import extract_skills
from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_match_three_of_five_is_sixty_percent() -> None:
    response = client.post(
        "/match",
        json={
            "resume_text": "Experienced with Python, SQL, Excel and Tableau.",
            "job_description": "Required skills: Python, SQL, Excel, AWS and Docker.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data == {
        "status": "ok",
        "mode": "standard",
        "score": 60.0,
        "matched_skills": ["excel", "python", "sql"],
        "missing_skills": ["aws", "docker"],
        "required_skills": ["aws", "docker", "excel", "python", "sql"],
        "candidate_skills": ["excel", "python", "sql", "tableau"],
    }


def test_match_handles_duplicates_and_case_whitespace() -> None:
    result = compute_standard_match(
        resume_text="  PYTHON   python   Sql \n\t SQL  ",
        job_description="PYTHON, python, SQL,   AWS, aws",
    )
    assert result.status == "ok"
    assert result.score == 66.67
    assert result.matched_skills == ["python", "sql"]
    assert result.missing_skills == ["aws"]
    assert result.required_skills == ["aws", "python", "sql"]


def test_match_resolves_aliases() -> None:
    response = client.post(
        "/match",
        json={
            "resume_text": "Built services with JS, TS, NodeJS, Postgres, and K8s.",
            "job_description": "Need JavaScript, TypeScript, Node.js, PostgreSQL, Kubernetes, and GCP.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["score"] == 83.33
    assert data["matched_skills"] == [
        "javascript",
        "kubernetes",
        "node.js",
        "postgresql",
        "typescript",
    ]
    assert data["missing_skills"] == ["google cloud"]


def test_boundary_aware_extraction_avoids_substrings() -> None:
    skills = extract_skills("Good experience with JavaScript, React, CSS, and Google Docs.")
    assert "javascript" in skills
    assert "react" in skills
    assert "css" in skills
    assert "java" not in skills
    assert "r" not in skills
    assert "c" not in skills
    assert "go" not in skills


def test_zero_overlap_returns_zero_not_null() -> None:
    response = client.post(
        "/match",
        json={
            "resume_text": "Proficient in Excel and Tableau.",
            "job_description": "Requires Rust, Kubernetes, and Terraform.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["score"] == 0.0
    assert data["matched_skills"] == []
    assert data["missing_skills"] == ["kubernetes", "rust", "terraform"]


def test_full_overlap_returns_hundred() -> None:
    response = client.post(
        "/match",
        json={
            "resume_text": "Python, SQL, Docker, AWS, FastAPI.",
            "job_description": "Must know Python, SQL, and Docker.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["score"] == 100.0
    assert data["missing_skills"] == []


def test_unrecognized_requirements_returns_insufficient_information() -> None:
    response = client.post(
        "/match",
        json={
            "resume_text": "Python and SQL developer.",
            "job_description": "Looking for a motivated team player with strong communication.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data == {
        "status": "insufficient_information",
        "mode": "standard",
        "score": None,
        "matched_skills": [],
        "missing_skills": [],
        "required_skills": [],
        "candidate_skills": ["python", "sql"],
    }


def test_invalid_inputs_return_422() -> None:
    assert client.post("/match", json={"resume_text": "Python"}).status_code == 422
    assert client.post("/match", json={"resume_text": "   ", "job_description": "SQL"}).status_code == 422
    assert client.post("/match", json={"resume_text": "Python", "job_description": ""}).status_code == 422
    assert (
        client.post(
            "/match",
            json={"resume_text": "a" * 50_001, "job_description": "SQL"},
        ).status_code
        == 422
    )
