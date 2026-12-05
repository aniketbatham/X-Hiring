"""Deterministic opportunity ranking built on top of standard and weighted matchers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.core.matcher import (
    SkillContribution,
    compute_standard_match,
    compute_weighted_match,
    validate_and_normalize_weights,
)
from app.core.opportunities import DemoOpportunity, list_demo_opportunities


@dataclass(frozen=True)
class RankedOpportunity:
    """Ranked fictional demo opportunity with match details and explanation."""

    rank: int
    opportunity: DemoOpportunity
    mode: Literal["standard", "weighted"]
    status: Literal["ok", "insufficient_information"]
    score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    contributions: list[SkillContribution]
    matched_weight: float
    total_weight: float
    explanation: str


def rank_opportunities(
    resume_text: str,
    mode: Literal["standard", "weighted"] = "weighted",
    custom_weights: dict[str, float] | None = None,
    location: str | None = None,
    experience: str | None = None,
    search: str | None = None,
    min_score: float | None = None,
) -> list[RankedOpportunity]:
    """Rank filtered fictional demo jobs deterministically against resume_text."""
    normalized_overrides = validate_and_normalize_weights(custom_weights)
    filtered_jobs = list_demo_opportunities(
        location=location,
        experience=experience,
        search=search,
    )

    preliminary: list[tuple[DemoOpportunity, object]] = []
    for job in filtered_jobs:
        if mode == "weighted":
            merged_weights = dict(job.weights)
            merged_weights.update(normalized_overrides)
            result = compute_weighted_match(
                resume_text=resume_text,
                job_description=job.description,
                weights=merged_weights,
            )
        else:
            result = compute_standard_match(
                resume_text=resume_text,
                job_description=job.description,
                include_contributions=True,
            )

        if min_score is not None:
            if result.score is None or result.score < min_score:
                continue

        preliminary.append((job, result))

    # Deterministic sort: highest score, then more matched skills, fewer missing skills, stable id
    preliminary.sort(
        key=lambda item: (
            -(item[1].score if item[1].score is not None else -1.0),
            -len(item[1].matched_skills),
            len(item[1].missing_skills),
            item[0].id,
        )
    )

    ranked: list[RankedOpportunity] = []
    for idx, (job, result) in enumerate(preliminary, start=1):
        ranked.append(
            RankedOpportunity(
                rank=idx,
                opportunity=job,
                mode=result.mode,
                status=result.status,
                score=result.score,
                matched_skills=result.matched_skills,
                missing_skills=result.missing_skills,
                required_skills=result.required_skills,
                contributions=result.contributions or [],
                matched_weight=result.matched_weight or 0.0,
                total_weight=result.total_weight or 0.0,
                explanation=result.explanation or "",
            )
        )
    return ranked
