"""Career advisor powered by google-genai with bounded timeouts, retry, and offline fallback."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.config import Settings, get_settings
from app.schemas import CareerAdviceRequest, CareerAdviceResponse, RoadmapStep

logger = logging.getLogger("hiretrack.advisor")


class _StructuredAdvicePayload(BaseModel):
    summary: str = Field(..., min_length=1)
    recommendations: list[str] = Field(..., min_length=1)
    priorities: list[str] = Field(..., min_length=1)
    roadmap: list[RoadmapStep] = Field(..., min_length=1)


def is_non_retryable_error(exc: Exception) -> bool:
    """Return True for invalid credentials or unsupported model errors that must not retry."""
    message = str(exc).lower()
    non_retryable_tokens = (
        "401",
        "403",
        "404",
        "api_key_invalid",
        "api key not valid",
        "invalid api key",
        "permission_denied",
        "unauthorized",
        "unauthenticated",
        "not_found",
        "not found",
        "unsupported model",
        "invalid_argument",
    )
    return any(token in message for token in non_retryable_tokens)


def is_transient_error(exc: Exception) -> bool:
    """Return True for rate-limit, timeout, or transient backend/network errors."""
    if isinstance(exc, TimeoutError):
        return True
    message = str(exc).lower()
    transient_tokens = (
        "429",
        "500",
        "502",
        "503",
        "504",
        "timeout",
        "timed out",
        "deadline",
        "rate limit",
        "resource_exhausted",
        "temporarily unavailable",
        "unavailable",
        "connection",
    )
    return any(token in message for token in transient_tokens)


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


def _default_client_factory(api_key: str, timeout_ms: int) -> Any:
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=timeout_ms),
    )


def _call_gemini_structured(
    client: Any,
    model: str,
    prompt: str,
    timeout_ms: int,
) -> _StructuredAdvicePayload:
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=700,
            response_mime_type="application/json",
            response_schema=_StructuredAdvicePayload,
            http_options=types.HttpOptions(timeout=timeout_ms),
        ),
    )
    raw_text = getattr(response, "text", None) or ""
    if not raw_text.strip():
        raise ValueError("Gemini returned an empty response.")
    parsed = json.loads(raw_text)
    return _StructuredAdvicePayload.model_validate(parsed)


def generate_career_advice(
    req: CareerAdviceRequest,
    settings: Settings | None = None,
    client_factory: Callable[[str, int], Any] | None = None,
) -> CareerAdviceResponse:
    """Generate career advice via google-genai with deadline, bounded retry, and fallback."""
    cfg = settings or get_settings()

    if not cfg.ai_enabled:
        return build_offline_advice(req, "AI_ENABLED=false")
    if not cfg.gemini_api_key:
        return build_offline_advice(req, "GEMINI_API_KEY not configured")

    factory = client_factory or _default_client_factory
    deadline = time.monotonic() + cfg.ai_timeout_seconds

    prompt = (
        "You are a concise career advisor for a college student or early-career candidate.\n"
        "Never invent or change numeric match scores.\n"
        f"Objective: {req.objective}\n"
        f"Deterministic coverage score: {req.score if req.score is not None else 'insufficient_information'}\n"
        f"Matched skills: {', '.join(req.matched_skills) or 'none'}\n"
        f"Missing skills: {', '.join(req.missing_skills) or 'none'}\n"
        f"Structured context: {req.candidate_context or 'none'}\n"
        "Return JSON with summary, recommendations, priorities, and roadmap (phase, focus, actions)."
    )

    max_attempts = 2  # 1 initial attempt + at most 1 transient retry
    last_reason = "AI request failed"

    for attempt in range(max_attempts):
        remaining_sec = deadline - time.monotonic()
        if remaining_sec <= 0.4:
            last_reason = "overall AI deadline exceeded"
            break

        timeout_ms = max(1000, int(remaining_sec * 1000))
        try:
            client = factory(cfg.gemini_api_key, timeout_ms)
            structured = _call_gemini_structured(
                client=client,
                model=cfg.gemini_model,
                prompt=prompt,
                timeout_ms=timeout_ms,
            )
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
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            logger.warning("Gemini returned invalid structured payload: %s", type(exc).__name__)
            last_reason = "invalid structured AI output"
            break
        except Exception as exc:
            logger.warning("Gemini call error (%s)", type(exc).__name__)
            if is_non_retryable_error(exc):
                last_reason = "invalid credentials or unsupported model"
                break
            if is_transient_error(exc) and attempt == 0 and (deadline - time.monotonic()) >= 1.0:
                last_reason = "transient AI timeout or rate limit"
                continue
            last_reason = "transient AI failure after retry" if attempt > 0 else "AI request error"
            break

    return build_offline_advice(req, last_reason)
