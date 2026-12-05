"""Gemini career advisor service with bounded deadlines, retries, and deterministic fallback."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable
from typing import Any

from google import genai
from pydantic import ValidationError

from app.config import Settings, get_settings
from app.schemas.advice import (
    CareerAdviceRequest,
    CareerAdviceResponse,
    GeminiAdvicePayload,
    RoadmapPhase,
)

logger = logging.getLogger(__name__)

NON_RETRIABLE_STATUS_CODES = {400, 401, 403, 404, 422}
TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}
MAX_RETRIES = 1


def build_offline_advice(
    request: CareerAdviceRequest,
    fallback_reason: str | None = None,
) -> CareerAdviceResponse:
    """Generate deterministic career advice when Gemini is disabled or unavailable."""
    matched = [s.strip() for s in request.matched_skills if s.strip()]
    missing = [s.strip() for s in request.missing_skills if s.strip()]

    if request.score is None:
        score_summary = "No recognized skill requirements were available to compute a coverage score."
    else:
        score_summary = f"Current deterministic required-skill coverage is {request.score:.1f}%."

    recommendations: list[str] = [
        f"Align your projects and bullet points directly with your objective: {request.objective}.",
        score_summary,
    ]
    if matched:
        recommendations.append(
            f"Highlight concrete outcomes using your matched skills: {', '.join(matched[:5])}."
        )
    if missing:
        recommendations.append(
            f"Close top requirement gaps by building one hands-on artifact for: {', '.join(missing[:3])}."
        )
    else:
        recommendations.append(
            "Verify depth across required skills through timed practice problems and system explanations."
        )

    if missing:
        priorities = [f"Learn and apply {skill}" for skill in missing[:4]]
    elif matched:
        priorities = [f"Demonstrate measurable project impact with {skill}" for skill in matched[:3]]
    else:
        priorities = [
            "Extract clear technical requirements from target job descriptions",
            "Document core technical skills with concrete project examples",
        ]

    top_gap = missing[0] if missing else "core target skills"
    secondary_gaps = ", ".join(missing[1:3]) if len(missing) > 1 else "end-to-end project testing"

    roadmap = [
        RoadmapPhase(
            phase="Weeks 1-2: Foundations & Gap Focus",
            actions=[
                f"Focus on {top_gap} through a small scoped build tied to '{request.objective}'.",
                "Rewrite resume project bullets using problem, tool, and measurable result.",
            ],
        ),
        RoadmapPhase(
            phase="Weeks 3-4: Portfolio Proof",
            actions=[
                f"Integrate {secondary_gaps} into a clean repository with automated tests.",
                "Re-run Resume Analyzer against target job descriptions to verify gap closure.",
            ],
        ),
        RoadmapPhase(
            phase="Weeks 5-6: Applications & Interview Prep",
            actions=[
                "Shortlist 5-8 aligned roles and track each stage in Application Tracker.",
                "Practice explaining architectural trade-offs from your matched skills.",
            ],
        ),
    ]

    return CareerAdviceResponse(
        source="offline_fallback",
        model=None,
        score=request.score,
        recommendations=recommendations,
        priorities=priorities,
        roadmap=roadmap,
        fallback_reason=fallback_reason,
    )


def _extract_status_code(exc: Exception) -> int | None:
    """Extract an HTTP status code from google-genai or httpx exceptions."""
    for attr in ("code", "status_code"):
        val = getattr(exc, attr, None)
        if isinstance(val, int):
            return val
    for resp_attr in ("response", "raw_response"):
        resp = getattr(exc, resp_attr, None)
        if resp is not None:
            status = getattr(resp, "status_code", None)
            if isinstance(status, int):
                return status
    return None


def _classify_non_retriable(status_code: int) -> str:
    if status_code in {401, 403}:
        return "Gemini authentication failed; using deterministic offline fallback."
    if status_code == 404:
        return "Configured Gemini model is unavailable or unsupported; using deterministic offline fallback."
    return f"Gemini request rejected (status {status_code}); using deterministic offline fallback."


def _classify_failure(exc: Exception, status_code: int | None) -> str:
    if isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower():
        return "Gemini request timed out; using deterministic offline fallback."
    if status_code == 429:
        return "Gemini rate limit reached; using deterministic offline fallback."
    if status_code is not None:
        return f"Gemini service error (status {status_code}); using deterministic offline fallback."
    return "Gemini service unavailable; using deterministic offline fallback."


def _build_prompt_input(request: CareerAdviceRequest) -> str:
    """Serialize only minimal structured candidate context (never raw resumes)."""
    structured_payload = {
        "objective": request.objective,
        "deterministic_coverage_score": request.score,
        "matched_skills": request.matched_skills,
        "missing_skills": request.missing_skills,
        "candidate_context": request.candidate_context,
    }
    return (
        "Provide concise, practical career advice for a student or early-career candidate "
        "based strictly on this structured summary. Do not invent or recalculate any numeric score.\n"
        f"{json.dumps(structured_payload)}"
    )


def _default_client_factory(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


def generate_career_advice(
    request: CareerAdviceRequest,
    settings: Settings | None = None,
    client_factory: Callable[[str], Any] | None = None,
) -> CareerAdviceResponse:
    """Return Gemini-backed career advice or deterministic offline fallback."""
    cfg = settings or get_settings()

    if not cfg.ai_enabled:
        return build_offline_advice(
            request,
            fallback_reason="AI advice is disabled (AI_ENABLED=false); using deterministic offline fallback.",
        )

    if not cfg.gemini_api_key or cfg.gemini_api_key == "your_gemini_api_key_here":
        return build_offline_advice(
            request,
            fallback_reason="GEMINI_API_KEY is not configured; using deterministic offline fallback.",
        )

    factory = client_factory or _default_client_factory
    deadline = time.monotonic() + cfg.ai_timeout_seconds
    prompt_input = _build_prompt_input(request)
    schema = GeminiAdvicePayload.model_json_schema()

    try:
        client = factory(cfg.gemini_api_key)
    except Exception:
        logger.warning("Failed to initialize Gemini client.")
        return build_offline_advice(
            request,
            fallback_reason="Unable to initialize Gemini client; using deterministic offline fallback.",
        )

    last_reason = "Gemini service unavailable; using deterministic offline fallback."

    for attempt in range(MAX_RETRIES + 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0.1:
            last_reason = "Gemini deadline exceeded; using deterministic offline fallback."
            break

        try:
            interaction = client.interactions.create(
                model=cfg.gemini_model,
                input=prompt_input,
                system_instruction=(
                    "You are HireTrack AI's career advisor for students. "
                    "Return actionable recommendations, prioritized next steps, and a short phased roadmap."
                ),
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema,
                },
                store=False,
                timeout=remaining,
            )
            raw_output = getattr(interaction, "output_text", None)
            if not raw_output:
                return build_offline_advice(
                    request,
                    fallback_reason="Gemini returned empty output; using deterministic offline fallback.",
                )
            parsed = GeminiAdvicePayload.model_validate_json(raw_output)
            return CareerAdviceResponse(
                source="gemini",
                model=cfg.gemini_model,
                score=request.score,
                recommendations=parsed.recommendations,
                priorities=parsed.priorities,
                roadmap=parsed.roadmap,
                fallback_reason=None,
            )
        except ValidationError:
            return build_offline_advice(
                request,
                fallback_reason="Gemini returned invalid structured output; using deterministic offline fallback.",
            )
        except Exception as exc:
            status_code = _extract_status_code(exc)
            if status_code in NON_RETRIABLE_STATUS_CODES:
                return build_offline_advice(
                    request,
                    fallback_reason=_classify_non_retriable(status_code),
                )

            last_reason = _classify_failure(exc, status_code)
            is_transient = (
                status_code in TRANSIENT_STATUS_CODES
                or isinstance(exc, TimeoutError)
                or "timeout" in type(exc).__name__.lower()
                or status_code is None
            )
            if attempt >= MAX_RETRIES or not is_transient:
                break

            backoff = min(0.3, max(0.0, deadline - time.monotonic() - 0.5))
            if backoff <= 0:
                break
            time.sleep(backoff)

    return build_offline_advice(request, fallback_reason=last_reason)
