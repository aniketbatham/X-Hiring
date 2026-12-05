"""Deterministic standard skill coverage matcher."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.core.skills import extract_skills


@dataclass(frozen=True)
class MatchResult:
    """Result of deterministic skill coverage calculation."""

    status: Literal["ok", "insufficient_information"]
    mode: Literal["standard"]
    score: float | None
    matched_skills: list[str]
    missing_skills: list[str]
    required_skills: list[str]
    candidate_skills: list[str]


def compute_standard_match(resume_text: str, job_description: str) -> MatchResult:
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
        )

    matched_set = required_set & candidate_set
    missing_set = required_set - candidate_set
    score = round((len(matched_set) / len(required_set)) * 100.0, 2)

    return MatchResult(
        status="ok",
        mode="standard",
        score=score,
        matched_skills=sorted(matched_set),
        missing_skills=sorted(missing_set),
        required_skills=sorted(required_set),
        candidate_skills=sorted(candidate_set),
    )
