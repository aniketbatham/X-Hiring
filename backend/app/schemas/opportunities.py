"""Schemas for Opportunity Explorer listing and ranking endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.core.matcher import validate_and_normalize_weights
from app.schemas.match import MAX_TEXT_LENGTH, SkillContributionSchema


class OpportunityItem(BaseModel):
    """Clearly labeled fictional demo opportunity."""

    id: str
    company: str
    role: str
    requirements: list[str]
    weights: dict[str, float]
    experience: str
    location: str
    description: str
    is_demo: bool = True
    demo_label: str


class OpportunitiesListResponse(BaseModel):
    """Response payload for GET /opportunities."""

    total: int
    is_demo_dataset: bool = True
    opportunities: list[OpportunityItem]


class RankOpportunitiesRequest(BaseModel):
    """Request payload for POST /opportunities/rank."""

    resume_text: str = Field(..., min_length=1, max_length=MAX_TEXT_LENGTH)
    mode: Literal["standard", "weighted"] = "weighted"
    weights: dict[str, float] = Field(default_factory=dict)
    location: str | None = Field(default=None, max_length=120)
    experience: str | None = Field(default=None, max_length=120)
    search: str | None = Field(default=None, max_length=120)
    min_score: float | None = Field(default=None, ge=0.0, le=100.0)

    @field_validator("resume_text")
    @classmethod
    def validate_resume_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("resume_text must not be empty or whitespace-only.")
        return stripped

    @field_validator("weights")
    @classmethod
    def validate_weights(cls, value: dict[str, float]) -> dict[str, float]:
        return validate_and_normalize_weights(value)


class RankedOpportunityItem(BaseModel):
    """Single ranked demo opportunity with deterministic match breakdown."""

    rank: int
    opportunity: OpportunityItem
    mode: Literal["standard", "weighted"]
    status: Literal["ok", "insufficient_information"]
    score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    contributions: list[SkillContributionSchema]
    matched_weight: float
    total_weight: float
    explanation: str


class RankOpportunitiesResponse(BaseModel):
    """Response payload for POST /opportunities/rank."""

    total: int
    mode: Literal["standard", "weighted"]
    is_demo_dataset: bool = True
    ranked_opportunities: list[RankedOpportunityItem]
