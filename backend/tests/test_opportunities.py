"""Tests for M6 weighted matching and opportunity ranking."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.matcher import compute_match

client = TestClient(app)


def test_weighted_coverage_five_three_two_examples() -> None:
    weights = {"python": 5, "sql": 3, "excel": 2}
    res_a = compute_match(["python", "sql"], ["python", "sql", "excel"], weights=weights)
    assert res_a.mode == "weighted"
    assert res_a.score == 80.0

    res_b = compute_match(["sql", "excel"], ["python", "sql", "excel"], weights=weights)
    assert res_b.score == 50.0


def test_equal_weights_reproduce_standard_coverage() -> None:
    std = compute_match(["python", "sql"], ["python", "sql", "aws", "docker"])
    eq = compute_match(
        ["python", "sql"],
        ["python", "sql", "aws", "docker"],
        weights={"python": 3, "sql": 3, "aws": 3, "docker": 3},
    )
    assert std.score == 50.0
    assert eq.score == std.score


def test_invalid_weights_rejected_with_422() -> None:
    for bad_weight in (0, -2):
        resp = client.post(
            "/match",
            json={
                "resume_text": "Python, SQL",
                "job_description": "Python, SQL, Excel",
                "weights": {"python": bad_weight},
            },
        )
        assert resp.status_code == 422


def test_demo_opportunities_count_and_labels() -> None:
    resp = client.get("/opportunities")
    assert resp.status_code == 200
    jobs = resp.json()
    assert len(jobs) >= 12
    assert all(job["is_demo"] is True for job in jobs)


def test_opportunity_ranking_modes_filters_and_tie_break() -> None:
    resume = "Skills: Python, SQL, Machine Learning"
    std_resp = client.post(
        "/opportunities/rank",
        json={"resume_text": resume, "mode": "standard"},
    )
    weighted_resp = client.post(
        "/opportunities/rank",
        json={"resume_text": resume, "mode": "weighted"},
    )
    assert std_resp.status_code == 200
    assert weighted_resp.status_code == 200

    std_items = std_resp.json()["items"]
    weighted_items = weighted_resp.json()["items"]
    assert len(std_items) >= 12
    assert len(weighted_items) >= 12

    # Ensure scores are sorted non-increasing
    scores = [item["match"]["score"] for item in weighted_items]
    assert scores == sorted(scores, reverse=True)

    # Filter by location and experience level
    filtered_resp = client.post(
        "/opportunities/rank",
        json={
            "resume_text": resume,
            "mode": "weighted",
            "location": "Remote",
            "experience_level": "Intern",
        },
    )
    assert filtered_resp.status_code == 200
    filtered_items = filtered_resp.json()["items"]
    assert len(filtered_items) >= 1
    assert all(
        item["opportunity"]["location"] == "Remote"
        and item["opportunity"]["experience_level"] == "Intern"
        for item in filtered_items
    )
