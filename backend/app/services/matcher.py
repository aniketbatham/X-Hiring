"""Pure deterministic skill matching and coverage calculation."""

from __future__ import annotations

import math
from typing import Iterable

from app.schemas import MatchResponse, SkillContribution
from app.services.skills import extract_skills, normalize_skill_name


def _dedupe_preserving_order(skills: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for skill in skills:
        norm = normalize_skill_name(skill)
        if norm and norm not in seen:
            seen.add(norm)
            result.append(norm)
    return result


def _normalize_weights(weights: dict[str, float] | None) -> dict[str, float] | None:
    if weights is None:
        return None
    normalized: dict[str, float] = {}
    for key, raw_val in weights.items():
        if not math.isfinite(raw_val) or raw_val <= 0:
            raise ValueError(f"Weight for '{key}' must be a positive finite number.")
        canonical = normalize_skill_name(key)
        normalized[canonical] = float(raw_val)
    return normalized


def compute_match(
    candidate_skills: Iterable[str],
    required_skills: Iterable[str],
    weights: dict[str, float] | None = None,
) -> MatchResponse:
    """Compute standard or weighted job coverage from normalized skill sets."""
    cand_list = _dedupe_preserving_order(candidate_skills)
    req_list = _dedupe_preserving_order(required_skills)
    cand_set = set(cand_list)

    norm_weights = _normalize_weights(weights)
    mode = "weighted" if norm_weights else "standard"

    if not req_list:
        return MatchResponse(
            score=None,
            status="insufficient_information",
            mode=mode,
            matched_skills=[],
            missing_skills=[],
            required_skills=[],
            candidate_skills=cand_list,
            contributions=[],
            explanation=(
                "No recognized required skills were found in the job description. "
                "Unable to compute coverage."
            ),
        )

    matched = [skill for skill in req_list if skill in cand_set]
    missing = [skill for skill in req_list if skill not in cand_set]

    skill_weights: dict[str, float] = {}
    for skill in req_list:
        if norm_weights:
            w = norm_weights.get(skill, 1.0)
        else:
            w = 1.0
        skill_weights[skill] = w

    total_weight = sum(skill_weights.values())
    if total_weight <= 0 or not math.isfinite(total_weight):
        return MatchResponse(
            score=None,
            status="insufficient_information",
            mode=mode,
            matched_skills=matched,
            missing_skills=missing,
            required_skills=req_list,
            candidate_skills=cand_list,
            contributions=[],
            explanation="Total required weight is invalid; unable to compute coverage.",
        )

    matched_weight = sum(skill_weights[s] for s in matched)
    score = round((matched_weight / total_weight) * 100.0, 2)

    contributions = [
        SkillContribution(
            skill=skill,
            matched=(skill in cand_set),
            weight=round(skill_weights[skill], 4),
            contribution=(
                round((skill_weights[skill] / total_weight) * 100.0, 2)
                if skill in cand_set
                else 0.0
            ),
        )
        for skill in req_list
    ]

    if mode == "weighted":
        explanation = (
            f"Weighted coverage: {matched_weight:.2f} / {total_weight:.2f} weight matched "
            f"({len(matched)} of {len(req_list)} required skills, {score}% coverage). "
            "Coverage measures skill overlap, not hiring probability."
        )
    else:
        explanation = (
            f"Matched {len(matched)} of {len(req_list)} recognized required skills "
            f"({score}% coverage). Coverage measures skill overlap, not hiring probability."
        )

    return MatchResponse(
        score=score,
        status="matched",
        mode=mode,
        matched_skills=matched,
        missing_skills=missing,
        required_skills=req_list,
        candidate_skills=cand_list,
        contributions=contributions,
        explanation=explanation,
    )


def match_texts(
    resume_text: str,
    job_description: str,
    weights: dict[str, float] | None = None,
) -> MatchResponse:
    """Extract skills from resume and job description and compute coverage."""
    candidate_skills = extract_skills(resume_text)
    required_skills = extract_skills(job_description)
    return compute_match(candidate_skills, required_skills, weights=weights)
