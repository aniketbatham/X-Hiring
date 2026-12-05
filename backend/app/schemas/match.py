"""Schemas for health and deterministic skill matching endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.matcher import validate_and_normalize_weights

MAX_TEXT_LENGTH = 50_000


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["ok"] = "ok"


class SkillContributionSchema(BaseModel):
    """Per-skill contribution breakdown."""

    skill: str
    weight: float
    matched: bool
    contribution_pct: float
    max_contribution_pct: float


class MatchRequest(BaseModel):
    """Request payload for standard or weighted skill coverage matching."""

    resume_text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    job_description: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    mode: Literal["standard", "weighted"] = "standard"
    weights: dict[str, float] = Field(default_factory=dict)
    include_contributions: bool = False

    @field_validator("resume_text", "job_description")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only inputs without logging raw text."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("Text input must not be empty or whitespace-only.")
        return stripped

    @field_validator("weights")
    @classmethod
    def validate_weights(cls, value: dict[str, float]) -> dict[str, float]:
        """Ensure all skill weights are finite and strictly positive."""
        return validate_and_normalize_weights(value)


class MatchResponse(BaseModel):
    """Response payload for standard or weighted skill coverage matching."""

    status: Literal["ok", "insufficient_information"]
    mode: Literal["standard", "weighted"] = "standard"
    score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    candidate_skills: list[str]
    contributions: list[SkillContributionSchema] | None = None
    matched_weight: float | None = None
    total_weight: float | None = None
    explanation: str | None = None
