"""Tests for M5 Gemini career advisor, retry rules, and offline fallback."""

from __future__ import annotations

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.schemas import CareerAdviceRequest
from app.services.advisor import generate_career_advice

client = TestClient(app)


def _test_settings(**overrides) -> Settings:
    base = dict(
        service_name="hiretrack-ai",
        db_path=__import__("pathlib").Path("data/test.db"),
        ai_enabled=True,
        gemini_model="gemini-3.5-flash-lite",
        ai_timeout_seconds=10.0,
        gemini_api_key="fake-key-for-mock-tests",
    )
    base.update(overrides)
    return Settings(**base)


def test_career_advice_offline_when_disabled(monkeypatch) -> None:
    monkeypatch.setenv("AI_ENABLED", "false")
    resp = client.post(
        "/career-advice",
        json={
            "objective": "Become a Data Analyst",
            "score": 60.0,
            "matched_skills": ["python", "sql", "excel"],
            "missing_skills": ["aws", "docker"],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "offline_fallback"
    assert data["model"] is None
    assert "60.0%" in data["summary"]
    assert len(data["priorities"]) >= 1
    assert len(data["roadmap"]) >= 1


def test_career_advice_gemini_success_mocked() -> None:
    payload = CareerAdviceRequest(
        objective="AI Engineer",
        score=60.0,
        matched_skills=["python", "sql"],
        missing_skills=["docker"],
    )
    valid_json = json.dumps(
        {
            "summary": "Solid Python/SQL base; add containerization.",
            "recommendations": ["Containerize a FastAPI service with Docker."],
            "priorities": ["Learn Docker fundamentals"],
            "roadmap": [
                {
                    "phase": "Week 1",
                    "focus": "Dockerize API",
                    "actions": ["Write a Dockerfile for your Python app"],
                }
            ],
        }
    )

    class FakeInteractions:
        def create(self, **_kwargs):
            return SimpleNamespace(output_text=valid_json)

    fake_client = SimpleNamespace(interactions=FakeInteractions())
    result = generate_career_advice(
        payload,
        settings=_test_settings(),
        client_factory=lambda _k, _t: fake_client,
    )
    assert result.mode == "gemini"
    assert result.model == "gemini-3.5-flash-lite"
    assert result.roadmap[0].focus == "Dockerize API"


def test_career_advice_retries_once_on_transient_error() -> None:
    calls = {"count": 0}
    valid_json = json.dumps(
        {
            "summary": "Recovered on retry.",
            "recommendations": ["Practice SQL joins."],
            "priorities": ["SQL"],
            "roadmap": [{"phase": "Week 1", "focus": "SQL", "actions": ["Solve 10 queries"]}],
        }
    )

    class FlakyInteractions:
        def create(self, **_kwargs):
            calls["count"] += 1
            if calls["count"] == 1:
                raise RuntimeError("429 rate limit exceeded")
            return SimpleNamespace(output_text=valid_json)

    result = generate_career_advice(
        CareerAdviceRequest(objective="Backend Intern", score=50.0),
        settings=_test_settings(),
        client_factory=lambda _k, _t: SimpleNamespace(interactions=FlakyInteractions()),
    )
    assert calls["count"] == 2
    assert result.mode == "gemini"


def test_career_advice_does_not_retry_auth_or_model_errors() -> None:
    for err_msg in ("401 API_KEY_INVALID", "404 NOT_FOUND unsupported model"):
        calls = {"count": 0}

        class BadInteractions:
            def __init__(self, msg: str) -> None:
                self.msg = msg

            def create(self, **_kwargs):
                calls["count"] += 1
                raise RuntimeError(self.msg)

        result = generate_career_advice(
            CareerAdviceRequest(objective="Data Intern", score=40.0),
            settings=_test_settings(),
            client_factory=lambda _k, _t, m=err_msg: SimpleNamespace(interactions=BadInteractions(m)),
        )
        assert calls["count"] == 1
        assert result.mode == "offline_fallback"


def test_career_advice_falls_back_on_invalid_json() -> None:
    class BadJsonInteractions:
        def create(self, **_kwargs):
            return SimpleNamespace(output_text="{not valid json")

    result = generate_career_advice(
        CareerAdviceRequest(objective="ML Intern", score=70.0, missing_skills=["pytorch"]),
        settings=_test_settings(),
        client_factory=lambda _k, _t: SimpleNamespace(interactions=BadJsonInteractions()),
    )
    assert result.mode == "offline_fallback"
    assert "pytorch" in result.priorities[0].lower()
