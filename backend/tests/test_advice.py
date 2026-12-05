"""Mocked tests for M5 Gemini career advisor and offline fallback."""

from __future__ import annotations

import json
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.schemas.advice import CareerAdviceRequest
from app.services.advisor import generate_career_advice

client = TestClient(app)


class FakeStatusError(Exception):
    """Fake SDK exception carrying an HTTP status code."""

    def __init__(self, status_code: int, message: str = "API error") -> None:
        super().__init__(message)
        self.code = status_code


def _sample_request(score: float | None = 60.0) -> CareerAdviceRequest:
    return CareerAdviceRequest(
        objective="Land a backend internship in 6 months",
        score=score,
        matched_skills=["python", "sql", "excel"],
        missing_skills=["aws", "docker"],
        candidate_context={"experience_level": "college_junior"},
    )


def _enabled_settings() -> Settings:
    return Settings(
        gemini_api_key="fake-test-key-never-logged",
        gemini_model="gemini-3.5-flash-lite",
        ai_enabled=True,
        ai_timeout_seconds=10.0,
    )


def test_advice_offline_when_ai_disabled() -> None:
    calls = 0

    def fail_if_called(_api_key: str) -> object:
        nonlocal calls
        calls += 1
        raise AssertionError("SDK client must not be invoked when AI_ENABLED=false")

    cfg = Settings(
        gemini_api_key="fake-key",
        gemini_model="gemini-3.5-flash-lite",
        ai_enabled=False,
        ai_timeout_seconds=10.0,
    )
    res = generate_career_advice(_sample_request(60.0), settings=cfg, client_factory=fail_if_called)
    assert calls == 0
    assert res.source == "offline_fallback"
    assert res.model is None
    assert res.score == 60.0
    assert res.fallback_reason is not None
    assert "disabled" in res.fallback_reason.lower()
    assert len(res.recommendations) >= 1
    assert len(res.priorities) >= 1
    assert len(res.roadmap) >= 1


def test_advice_offline_when_missing_api_key() -> None:
    cfg = Settings(
        gemini_api_key="",
        gemini_model="gemini-3.5-flash-lite",
        ai_enabled=True,
        ai_timeout_seconds=10.0,
    )
    res = generate_career_advice(_sample_request(75.0), settings=cfg)
    assert res.source == "offline_fallback"
    assert res.score == 75.0
    assert "gemini_api_key" in (res.fallback_reason or "").lower()


def test_advice_gemini_success_and_score_cannot_be_altered() -> None:
    valid_json = json.dumps(
        {
            "score": 99.9,  # Extra field that must never override deterministic score
            "recommendations": ["Containerize your FastAPI project with Docker."],
            "priorities": ["Learn Docker fundamentals", "Deploy a sample service on AWS"],
            "roadmap": [
                {
                    "phase": "Weeks 1-2",
                    "actions": ["Write a Dockerfile for HireTrack AI", "Add CI tests"],
                }
            ],
        }
    )

    captured_kwargs: dict[str, object] = {}

    class FakeInteractions:
        def create(self, **kwargs: object) -> SimpleNamespace:
            captured_kwargs.update(kwargs)
            return SimpleNamespace(output_text=valid_json)

    fake_client = SimpleNamespace(interactions=FakeInteractions())
    res = generate_career_advice(
        _sample_request(60.0),
        settings=_enabled_settings(),
        client_factory=lambda _key: fake_client,
    )
    assert res.source == "gemini"
    assert res.model == "gemini-3.5-flash-lite"
    assert res.score == 60.0
    assert res.fallback_reason is None
    assert res.recommendations == ["Containerize your FastAPI project with Docker."]
    assert captured_kwargs["store"] is False


def test_advice_does_not_retry_invalid_credentials_or_unsupported_model() -> None:
    for status_code, expected_phrase in ((401, "authentication"), (403, "authentication"), (404, "model")):
        attempts = 0

        class FakeInteractions:
            def create(self, **_kwargs: object) -> object:
                nonlocal attempts
                attempts += 1
                raise FakeStatusError(status_code)

        res = generate_career_advice(
            _sample_request(50.0),
            settings=_enabled_settings(),
            client_factory=lambda _key: SimpleNamespace(interactions=FakeInteractions()),
        )
        assert attempts == 1
        assert res.source == "offline_fallback"
        assert res.score == 50.0
        assert expected_phrase in (res.fallback_reason or "").lower()
        assert "fake-test-key" not in (res.fallback_reason or "")


def test_advice_retries_once_on_rate_limit_and_recovers() -> None:
    attempts = 0

    class FakeInteractions:
        def create(self, **_kwargs: object) -> SimpleNamespace:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise FakeStatusError(429, "Rate limit")
            return SimpleNamespace(
                output_text=json.dumps(
                    {
                        "recommendations": ["Focus on AWS and Docker."],
                        "priorities": ["Docker", "AWS"],
                        "roadmap": [{"phase": "Week 1", "actions": ["Build container demo"]}],
                    }
                )
            )

    res = generate_career_advice(
        _sample_request(60.0),
        settings=_enabled_settings(),
        client_factory=lambda _key: SimpleNamespace(interactions=FakeInteractions()),
    )
    assert attempts == 2
    assert res.source == "gemini"
    assert res.score == 60.0


def test_advice_rate_limit_exhausted_falls_back_after_one_retry() -> None:
    attempts = 0

    class FakeInteractions:
        def create(self, **_kwargs: object) -> object:
            nonlocal attempts
            attempts += 1
            raise FakeStatusError(429, "Too many requests")

    res = generate_career_advice(
        _sample_request(40.0),
        settings=_enabled_settings(),
        client_factory=lambda _key: SimpleNamespace(interactions=FakeInteractions()),
    )
    assert attempts == 2
    assert res.source == "offline_fallback"
    assert res.score == 40.0
    assert "rate limit" in (res.fallback_reason or "").lower()


def test_advice_timeout_falls_back_cleanly() -> None:
    attempts = 0

    class FakeInteractions:
        def create(self, **_kwargs: object) -> object:
            nonlocal attempts
            attempts += 1
            raise TimeoutError("Request timed out")

    res = generate_career_advice(
        _sample_request(60.0),
        settings=_enabled_settings(),
        client_factory=lambda _key: SimpleNamespace(interactions=FakeInteractions()),
    )
    assert attempts <= 2
    assert res.source == "offline_fallback"
    assert res.score == 60.0
    assert "timed out" in (res.fallback_reason or "").lower()


def test_advice_invalid_json_output_falls_back() -> None:
    class FakeInteractions:
        def create(self, **_kwargs: object) -> SimpleNamespace:
            return SimpleNamespace(output_text="{not valid json")

    res = generate_career_advice(
        _sample_request(60.0),
        settings=_enabled_settings(),
        client_factory=lambda _key: SimpleNamespace(interactions=FakeInteractions()),
    )
    assert res.source == "offline_fallback"
    assert "invalid structured output" in (res.fallback_reason or "").lower()


def test_advice_endpoint_and_input_validation(monkeypatch: object) -> None:
    monkeypatch.setenv("AI_ENABLED", "false")
    response = client.post(
        "/career-advice",
        json={
            "objective": "Become a Data Engineer",
            "score": 60.0,
            "matched_skills": ["python", "sql"],
            "missing_skills": ["docker", "aws"],
            "candidate_context": {"experience_level": "student"},
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["source"] == "offline_fallback"
    assert data["score"] == 60.0

    # Reject raw resume passed inside candidate_context
    bad = client.post(
        "/career-advice",
        json={
            "objective": "Become a Data Engineer",
            "candidate_context": {"resume_text": "My full raw resume..."},
        },
    )
    assert bad.status_code == 422
