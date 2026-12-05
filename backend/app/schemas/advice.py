"""Schemas for career advice endpoint and structured AI output."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RoadmapPhase(BaseModel):
    """Single phase in a structured learning/action roadmap."""

    phase: str = Field(..., min_length=1, max_length=120)
    actions: list[str] = Field(..., min_length=1, max_length=6)


class GeminiAdvicePayload(BaseModel):
    """Structured JSON schema enforced on Gemini model output."""

    recommendations: list[str] = Field(..., min_length=1, max_length=6)
    priorities: list[str] = Field(..., min_length=1, max_length=6)
    roadmap: list[RoadmapPhase] = Field(..., min_length=1, max_length=4)


class CareerAdviceRequest(BaseModel):
    """Minimal structured context sent to the career advisor (no raw resumes)."""

    objective: str = Field(..., min_length=1, max_length=1000)
    score: float | None = Field(default=None, ge=0.0, le=100.0)
    matched_skills: list[str] = Field(default_factory=list, max_length=60)
    missing_skills: list[str] = Field(default_factory=list, max_length=60)
    candidate_context: dict[str, str] = Field(default_factory=dict)

    @field_validator("objective")
    @classmethod
    def validate_objective(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Objective must not be blank.")
        return stripped

    @field_validator("candidate_context")
    @classmethod
    def validate_candidate_context(cls, value: dict[str, str]) -> dict[str, str]:
        if len(value) > 10:
            raise ValueError("candidate_context may contain at most 10 fields.")
        cleaned: dict[str, str] = {}
        for key, item in value.items():
            k = key.strip()
            v = item.strip()
            if not k or len(k) > 50:
                raise ValueError("candidate_context keys must be 1 to 50 characters.")
            if k.lower() in {"resume", "resume_text", "raw_resume"}:
                raise ValueError("Do not pass raw resume text in candidate_context.")
            if len(v) > 200:
                raise ValueError("candidate_context values must be at most 200 characters.")
            if v:
                cleaned[k] = v
        return cleaned


class CareerAdviceResponse(BaseModel):
    """Response payload for POST /career-advice."""

    source: Literal["gemini", "offline_fallback"]
    model: str | None = None
    score: float | None = None
    recommendations: list[str]
    priorities: list[str]
    roadmap: list[RoadmapPhase]
    fallback_reason: str | None = None
