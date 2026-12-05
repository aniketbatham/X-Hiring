"""Deterministic standard and weighted skill coverage matchers."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from app.core.skills import canonicalize_skill, extract_skills


@dataclass(frozen=True)
class SkillContribution:
    """Per-skill contribution breakdown for explainable matching."""

    skill: str
    weight: float
    matched: bool
    contribution_pct: float
    max_contribution_pct: float


@dataclass(frozen=True)
class MatchResult:
    """Result of deterministic skill coverage calculation."""

    status: Literal["ok", "insufficient_information"]
    mode: Literal["standard", "weighted"]
    score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    candidate_skills: list[str]
    contributions: list[SkillContribution] | None = None
    matched_weight: float | None = None
    total_weight: float | None = None
    explanation: str | None = None


def validate_and_normalize_weights(weights: dict[str, float] | None) -> dict[str, float]:
    """Validate finite positive weights and map skill aliases to canonical names."""
    if not weights:
        return {}

    normalized: dict[str, float] = {}
    for raw_skill, raw_weight in weights.items():
        canonical = canonicalize_skill(raw_skill)
        if not canonical:
            raise ValueError("Skill weight keys must not be empty.")
        if isinstance(raw_weight, bool) or not isinstance(raw_weight, (int, float)):
            raise ValueError(f"Weight for '{raw_skill}' must be a positive finite number.")
        weight = float(raw_weight)
        if not math.isfinite(weight) or weight <= 0.0:
            raise ValueError(f"Weight for '{raw_skill}' must be positive and finite.")
        if canonical in normalized and normalized[canonical] != weight:
            raise ValueError(f"Conflicting duplicate weights provided for '{canonical}'.")
        normalized[canonical] = weight
    return normalized


def _build_contributions(
    required_sorted: list[str],
    matched_set: set[str],
    skill_weights: dict[str, float],
    total_weight: float,
) -> list[SkillContribution]:
    items = [
        SkillContribution(
            skill=skill,
            weight=round(skill_weights[skill], 4),
            matched=skill in matched_set,
            contribution_pct=round((skill_weights[skill] / total_weight) * 100.0, 2)
            if skill in matched_set
            else 0.0,
            max_contribution_pct=round((skill_weights[skill] / total_weight) * 100.0, 2),
        )
        for skill in required_sorted
    ]
    items.sort(key=lambda item: (-item.weight, item.skill))
    return items


def compute_standard_match(
    resume_text: str,
    job_description: str,
    include_contributions: bool = False,
) -> MatchResult:
    """Compute unique required-skill coverage percentage without AI or HTTP side effects."""
    candidate_set = set(extract_skills(resume_text))
    required_set = set(extract_skills(job_description))

    if not required_set:
        return MatchResult(
            status="insufficient_information",
            mode="standard",
            score=None,
            matched_skills=[],
            missing_skills=[],
            required_skills=[],
            candidate_skills=sorted(candidate_set),
            contributions=[] if include_contributions else None,
            matched_weight=0.0 if include_contributions else None,
            total_weight=0.0 if include_contributions else None,
            explanation="No recognized skill requirements found in job description."
            if include_contributions
            else None,
        )

    matched_set = required_set & candidate_set
    missing_set = required_set - candidate_set
    required_sorted = sorted(required_set)
    score = round((len(matched_set) / len(required_set)) * 100.0, 2)

    if not include_contributions:
        return MatchResult(
            status="ok",
            mode="standard",
            score=score,
            matched_skills=sorted(matched_set),
            missing_skills=sorted(missing_set),
            required_skills=required_sorted,
            candidate_skills=sorted(candidate_set),
        )

    unit_weights = {skill: 1.0 for skill in required_sorted}
    total_weight = float(len(required_sorted))
    matched_weight = float(len(matched_set))
    contributions = _build_contributions(required_sorted, matched_set, unit_weights, total_weight)
    explanation = (
        f"Matched {len(matched_set)} of {len(required_sorted)} unique required skills "
        f"({score:.1f}% equal-weight coverage)."
    )
    return MatchResult(
        status="ok",
        mode="standard",
        score=score,
        matched_skills=sorted(matched_set),
        missing_skills=sorted(missing_set),
        required_skills=required_sorted,
        candidate_skills=sorted(candidate_set),
        contributions=contributions,
        matched_weight=matched_weight,
        total_weight=total_weight,
        explanation=explanation,
    )


def compute_weighted_match(
    resume_text: str,
    job_description: str,
    weights: dict[str, float] | None = None,
) -> MatchResult:
    """Compute weighted required-skill coverage with zero-denominator guard and contributions."""
    normalized_weights = validate_and_normalize_weights(weights)
    candidate_set = set(extract_skills(resume_text))
    required_set = set(extract_skills(job_description))

    if not required_set:
        return MatchResult(
            status="insufficient_information",
            mode="weighted",
            score=None,
            matched_skills=[],
            missing_skills=[],
            required_skills=[],
            candidate_skills=sorted(candidate_set),
            contributions=[],
            matched_weight=0.0,
            total_weight=0.0,
            explanation="No recognized skill requirements found in job description.",
        )

    required_sorted = sorted(required_set)
    skill_weights = {skill: normalized_weights.get(skill, 1.0) for skill in required_sorted}
    total_weight = sum(skill_weights.values())
    if not math.isfinite(total_weight) or total_weight <= 0.0:
        return MatchResult(
            status="insufficient_information",
            mode="weighted",
            score=None,
            matched_skills=[],
            missing_skills=[],
            required_skills=[],
            candidate_skills=sorted(candidate_set),
            contributions=[],
            matched_weight=0.0,
            total_weight=0.0,
            explanation="Total required skill weight must be positive.",
        )

    matched_set = required_set & candidate_set
    missing_set = required_set - candidate_set
    matched_weight = sum(skill_weights[skill] for skill in matched_set)
    score = round((matched_weight / total_weight) * 100.0, 2)
    contributions = _build_contributions(required_sorted, matched_set, skill_weights, total_weight)

    top_missing = [c.skill for c in contributions if not c.matched][:2]
    if top_missing:
        gap_note = f" Highest-weight gaps: {', '.join(top_missing)}."
    else:
        gap_note = " All required skills matched."

    explanation = (
        f"Matched weight {round(matched_weight, 2)} of {round(total_weight, 2)} "
        f"({score:.1f}% weighted coverage).{gap_note}"
    )

    return MatchResult(
        status="ok",
        mode="weighted",
        score=score,
        matched_skills=sorted(matched_set),
        missing_skills=sorted(missing_set),
        required_skills=required_sorted,
        candidate_skills=sorted(candidate_set),
        contributions=contributions,
        matched_weight=round(matched_weight, 4),
        total_weight=round(total_weight, 4),
        explanation=explanation,
    )
