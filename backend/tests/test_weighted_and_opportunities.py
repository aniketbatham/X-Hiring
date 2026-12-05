"""Tests for M6 weighted skill matching and Opportunity Explorer ranking."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.matcher import compute_standard_match, compute_weighted_match
from app.core.opportunities import DEMO_OPPORTUNITIES
from app.core.ranking import rank_opportunities
from app.main import app

client = TestClient(app)


def test_weighted_match_5_3_2_examples() -> None:
    jd = "Required skills: Python, SQL, and Excel."
    weights = {"python": 5, "sql": 3, "excel": 2}

    res_py_sql = client.post(
        "/match",
        json={
            "resume_text": "Proficient in Python and SQL.",
            "job_description": jd,
            "mode": "weighted",
            "weights": weights,
        },
    )
    assert res_py_sql.status_code == 200
    data1 = res_py_sql.json()
    assert data1["status"] == "ok"
    assert data1["mode"] == "weighted"
    assert data1["score"] == 80.0
    assert data1["matched_weight"] == 8.0
    assert data1["total_weight"] == 10.0
    assert len(data1["contributions"]) == 3

    res_sql_excel = client.post(
        "/match",
        json={
            "resume_text": "Proficient in SQL and Excel.",
            "job_description": jd,
            "mode": "weighted",
            "weights": weights,
        },
    )
    assert res_sql_excel.status_code == 200
    assert res_sql_excel.json()["score"] == 50.0


def test_equal_weights_reproduce_standard_coverage() -> None:
    resume = "Experienced with Python, SQL, Excel and Tableau."
    jd = "Required skills: Python, SQL, Excel, AWS and Docker."
    std = compute_standard_match(resume, jd)
    equal_weighted = compute_weighted_match(
        resume,
        jd,
        weights={"python": 4, "sql": 4, "excel": 4, "aws": 4, "docker": 4},
    )
    assert std.score == 60.0
    assert equal_weighted.score == std.score
    assert equal_weighted.matched_skills == std.matched_skills
    assert equal_weighted.missing_skills == std.missing_skills


def test_weighted_match_empty_requirements_guards_zero_denominator() -> None:
    res = client.post(
        "/match",
        json={
            "resume_text": "Python and SQL.",
            "job_description": "Seeking an enthusiastic communicator.",
            "mode": "weighted",
            "weights": {"python": 5},
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "insufficient_information"
    assert data["score"] is None
    assert data["total_weight"] == 0.0


def test_weighted_match_normalizes_aliases_and_rejects_invalid_weights() -> None:
    res = client.post(
        "/match",
        json={
            "resume_text": "Python and PostgreSQL.",
            "job_description": "Need Python, PostgreSQL, and Docker.",
            "mode": "weighted",
            "weights": {"py": 5, "postgres": 3, "docker": 2},
        },
    )
    assert res.status_code == 200
    assert res.json()["score"] == 80.0

    for bad_weights in (
        {"python": 0},
        {"python": -3},
        {"python": 5, "py": 2},  # conflicting alias weights
    ):
        bad = client.post(
            "/match",
            json={
                "resume_text": "Python",
                "job_description": "Python",
                "mode": "weighted",
                "weights": bad_weights,
            },
        )
        assert bad.status_code == 422

    with pytest.raises(ValueError):
        compute_weighted_match("Python", "Python", weights={"python": float("inf")})
    with pytest.raises(ValueError):
        compute_weighted_match("Python", "Python", weights={"python": float("nan")})


def test_opportunities_list_has_at_least_12_fictional_demo_jobs() -> None:
    assert len(DEMO_OPPORTUNITIES) >= 12
    response = client.get("/opportunities")
    assert response.status_code == 200
    data = response.json()
    assert data["is_demo_dataset"] is True
    assert data["total"] >= 12
    for item in data["opportunities"]:
        assert item["is_demo"] is True
        assert "demo" in item["demo_label"].lower()
        assert len(item["requirements"]) > 0
        assert all(w > 0 for w in item["weights"].values())


def test_opportunities_filters_and_ranking_modes() -> None:
    remote_interns = client.get("/opportunities", params={"location": "Remote", "experience": "Intern"})
    assert remote_interns.status_code == 200
    assert remote_interns.json()["total"] >= 1
    for item in remote_interns.json()["opportunities"]:
        assert "remote" in item["location"].lower()
        assert "intern" in item["experience"].lower()

    ranked_weighted = client.post(
        "/opportunities/rank",
        json={
            "resume_text": "Strong SQL, Excel, Power BI, Tableau, Data Visualization.",
            "mode": "weighted",
        },
    )
    assert ranked_weighted.status_code == 200
    w_data = ranked_weighted.json()
    assert w_data["is_demo_dataset"] is True
    assert w_data["mode"] == "weighted"
    top = w_data["ranked_opportunities"][0]
    assert top["rank"] == 1
    assert top["opportunity"]["id"] == "demo-job-07"
    assert top["score"] == 100.0
    assert len(top["contributions"]) > 0

    ranked_standard = client.post(
        "/opportunities/rank",
        json={
            "resume_text": "Strong SQL, Excel, Power BI, Tableau, Data Visualization.",
            "mode": "standard",
            "min_score": 50.0,
        },
    )
    assert ranked_standard.status_code == 200
    s_data = ranked_standard.json()
    assert all(item["score"] >= 50.0 for item in s_data["ranked_opportunities"])


def test_opportunity_ranking_tie_breaking_is_deterministic() -> None:
    # A candidate with no matching skills gets 0.0 across all jobs;
    # tie-breaker orders by fewest missing skills then stable job id.
    ranked = rank_opportunities(resume_text="Agile", mode="standard")
    scores = [item.score for item in ranked]
    assert all(s == 0.0 for s in scores)
    for left, right in zip(ranked, ranked[1:]):
        assert (len(left.missing_skills), left.opportunity.id) <= (
            len(right.missing_skills),
            right.opportunity.id,
        )
