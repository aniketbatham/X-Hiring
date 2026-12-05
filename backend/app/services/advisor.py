"""Career advisor powered by google-genai Interactions API with bounded timeouts, retry, and fallback."""

from __future__ import annotations

from typing import Any, Callable

from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.schemas import CareerAdviceRequest, CareerAdviceResponse, RoadmapStep
from app.services.gemini_client import (
    call_structured_interaction,
    is_non_retryable_error,
    is_transient_error,
)

__all__ = [
    "build_offline_advice",
    "generate_career_advice",
    "is_non_retryable_error",
    "is_transient_error",
]


class _StructuredAdvicePayload(BaseModel):
    summary: str = Field(..., min_length=1)
    recommendations: list[str] = Field(..., min_length=1)
    priorities: list[str] = Field(..., min_length=1)
    roadmap: list[RoadmapStep] = Field(..., min_length=1)


def build_offline_advice(
    req: CareerAdviceRequest,
    reason: str,
) -> CareerAdviceResponse:
    """Deterministic fallback advice that never invents or modifies coverage scores."""
    score_note = (
        f"Current deterministic coverage is {req.score}%."
        if req.score is not None
        else "Coverage is currently unknown (insufficient required skills detected)."
    )
    matched = req.matched_skills[:6]
    missing = req.missing_skills[:6]

    if missing:
        priorities = [f"Close gap in {skill} with one hands-on mini-project" for skill in missing[:3]]
        recommendations = [
            f"Keep highlighting verified strengths ({', '.join(matched)}) in project bullets."
            if matched
            else "Surface concrete project evidence for your core technical skills.",
            f"Focus first on {missing[0]} because it directly bridges a missing requirement.",
            "Track each target role and record interview feedback to refine your portfolio.",
        ]
        roadmap = [
            RoadmapStep(
                phase="Weeks 1-2",
                focus=f"Core gap: {missing[0]}",
                actions=[
                    f"Build a small end-to-end sample showcasing {missing[0]}.",
                    "Document measurable results in your resume bullets.",
                ],
            ),
            RoadmapStep(
                phase="Weeks 3-4",
                focus=f"Secondary gaps: {', '.join(missing[1:3]) or 'Applied practice'}",
                actions=[
                    "Combine your existing skills with the missing tools in one capstone.",
                    "Apply selectively to roles above 60% weighted coverage.",
                ],
            ),
        ]
    else:
        priorities = [
            "Deepen portfolio impact with quantified outcomes",
            "Practice role-specific technical and behavioral interviews",
        ]
        recommendations = [
            f"Your listed skills already cover the recognized requirements for '{req.objective}'.",
            "Prepare concise STAR stories backed by metrics from your projects.",
        ]
        roadmap = [
            RoadmapStep(
                phase="Weeks 1-2",
                focus="Interview & portfolio readiness",
                actions=[
                    "Polish README and live demos for your top 2 projects.",
                    "Run mock technical questions aligned with the target role.",
                ],
            )
        ]

    return CareerAdviceResponse(
        mode="offline_fallback",
        model=None,
        summary=f"Offline guidance for '{req.objective}'. {score_note}",
        recommendations=recommendations,
        priorities=priorities,
        roadmap=roadmap,
        disclaimer=(
            f"Offline deterministic fallback active ({reason}). "
            "Coverage scores are calculated deterministically and never modified by AI."
        ),
    )


def generate_career_advice(
    req: CareerAdviceRequest,
    settings: Settings | None = None,
    client_factory: Callable[[str, int], Any] | None = None,
) -> CareerAdviceResponse:
    """Generate career advice via google-genai Interactions API with deadline, bounded retry, and fallback."""
    cfg = settings or get_settings()

    prompt = (
        f"Objective: {req.objective}\n"
        f"Deterministic coverage score: {req.score if req.score is not None else 'insufficient_information'}\n"
        f"Matched skills: {', '.join(req.matched_skills) or 'none'}\n"
        f"Missing skills: {', '.join(req.missing_skills) or 'none'}\n"
        f"Structured context: {req.candidate_context or 'none'}\n"
        "Return JSON with summary, recommendations, priorities, and roadmap (phase, focus, actions)."
    )

    structured, _used_calls, failure_reason = call_structured_interaction(
        prompt=prompt,
        system_instruction=(
            "You are a concise career advisor for a college student or early-career candidate. "
            "Never invent or change numeric match scores."
        ),
        schema_cls=_StructuredAdvicePayload,
        settings=cfg,
        client_factory=client_factory,
    )
    if structured is not None:
        return CareerAdviceResponse(
            mode="gemini",
            model=cfg.gemini_model,
            summary=structured.summary,
            recommendations=structured.recommendations,
            priorities=structured.priorities,
            roadmap=structured.roadmap,
            disclaimer=(
                "Generated by Gemini from structured skill context. "
                "Deterministic coverage score is calculated separately and unchanged."
            ),
        )

    return build_offline_advice(req, failure_reason or "AI request failed")
