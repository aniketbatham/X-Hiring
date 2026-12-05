"""Schemas for health and deterministic skill matching endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MAX_TEXT_LENGTH = 50_000


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["ok"] = "ok"


class MatchRequest(BaseModel):
    """Request payload for standard skill coverage matching."""

    resume_text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    job_description: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)

    @field_validator("resume_text", "job_description")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only inputs without logging raw text."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Text input must not be empty or whitespace-only.")
        return stripped


class MatchResponse(BaseModel):
    """Response payload for standard skill coverage matching."""

    status: Literal["ok", "insufficient_information"]
    mode: Literal["standard"] = "standard"
    score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    candidate_skills: list[str]
