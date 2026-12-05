"""Shared google-genai Interactions API helper with bounded timeouts, single retry, and fallback guards."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, TypeVar

import httpx
from google import genai
from pydantic import BaseModel, ValidationError

from app.config import Settings

logger = logging.getLogger("hiretrack.gemini")

SchemaT = TypeVar("SchemaT", bound=BaseModel)


def is_non_retryable_error(exc: Exception) -> bool:
    """Return True for invalid credentials or unsupported model errors that must not retry."""
    for attr in ("code", "status_code"):
        code = getattr(exc, attr, None)
        if code in {400, 401, 403, 404, 422}:
            return True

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
    for attr in ("code", "status_code"):
        code = getattr(exc, attr, None)
        if code in {408, 429, 500, 502, 503, 504}:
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


def _default_client_factory(api_key: str, _timeout_ms: int) -> Any:
    return genai.Client(api_key=api_key)


def _strip_json_fences(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def _call_openrouter_structured(
    *,
    prompt: str,
    system_instruction: str,
    schema_cls: type[SchemaT],
    settings: Settings,
    effective_deadline: float,
) -> tuple[SchemaT | None, int, str | None]:
    schema_json = schema_cls.model_json_schema()
    sys_prompt = (
        f"{system_instruction}\n\n"
        "You MUST respond with valid JSON only (no markdown fences) conforming to this JSON schema:\n"
        f"{json.dumps(schema_json)}"
    )
    used_calls = 0
    last_reason = "OpenRouter AI request failed"

    for attempt in range(2):
        remaining_sec = effective_deadline - time.monotonic()
        if remaining_sec <= 0.4:
            last_reason = "overall AI deadline exceeded"
            break

        per_call_sec = min(max(settings.ai_timeout_seconds, 12.0), remaining_sec)
        used_calls += 1

        try:
            resp = httpx.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key}",
                    "HTTP-Referer": "https://x-hiring.vercel.app",
                    "X-Title": "X Hiring",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.openrouter_model,
                    "messages": [
                        {"role": "system", "content": sys_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                    "max_tokens": 1400,
                },
                timeout=max(2.0, per_call_sec),
            )
            if resp.status_code in {400, 401, 402, 403, 404, 422}:
                last_reason = f"OpenRouter HTTP {resp.status_code}"
                break
            if resp.status_code in {408, 429, 500, 502, 503, 504}:
                if attempt == 0 and (effective_deadline - time.monotonic()) >= 1.5:
                    last_reason = "transient OpenRouter rate limit or timeout"
                    continue
                last_reason = f"OpenRouter HTTP {resp.status_code}"
                break
            resp.raise_for_status()
            payload = resp.json()
            raw_text = (
                payload.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
            )
            if not isinstance(raw_text, str) or not raw_text.strip():
                raise ValueError("OpenRouter returned an empty response.")
            parsed = schema_cls.model_validate(json.loads(_strip_json_fences(raw_text)))
            return parsed, used_calls, None
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            logger.warning("OpenRouter returned invalid structured payload: %s", type(exc).__name__)
            last_reason = "invalid structured AI output"
            break
        except httpx.TimeoutException:
            if attempt == 0 and (effective_deadline - time.monotonic()) >= 1.5:
                last_reason = "OpenRouter request timed out"
                continue
            last_reason = "OpenRouter request timed out"
            break
        except Exception as exc:
            logger.warning("OpenRouter call error (%s)", type(exc).__name__)
            last_reason = "OpenRouter request error"
            break

    return None, used_calls, last_reason


def call_structured_interaction(
    *,
    prompt: str,
    system_instruction: str,
    schema_cls: type[SchemaT],
    settings: Settings,
    deadline: float | None = None,
    client_factory: Callable[[str, int], Any] | None = None,
) -> tuple[SchemaT | None, int, str | None]:
    """Call Gemini Interactions API or OpenRouter with structured JSON output, deadline, and max 1 transient retry.

    Returns (parsed_payload, used_model_calls, failure_reason).
    """
    if not settings.ai_enabled:
        return None, 0, "AI_ENABLED=false"

    effective_deadline = deadline if deadline is not None else (time.monotonic() + settings.ai_timeout_seconds)

    if client_factory is None and settings.openrouter_api_key and not settings.gemini_api_key:
        return _call_openrouter_structured(
            prompt=prompt,
            system_instruction=system_instruction,
            schema_cls=schema_cls,
            settings=settings,
            effective_deadline=effective_deadline,
        )

    if not settings.gemini_api_key:
        if settings.openrouter_api_key:
            return _call_openrouter_structured(
                prompt=prompt,
                system_instruction=system_instruction,
                schema_cls=schema_cls,
                settings=settings,
                effective_deadline=effective_deadline,
            )
        return None, 0, "GEMINI_API_KEY not configured"

    factory = client_factory or _default_client_factory
    schema_json = schema_cls.model_json_schema()

    used_calls = 0
    last_reason = "AI request failed"

    for attempt in range(2):  # 1 initial attempt + at most 1 transient retry
        remaining_sec = effective_deadline - time.monotonic()
        if remaining_sec <= 0.4:
            last_reason = "overall AI deadline exceeded"
            break

        per_call_sec = min(settings.ai_timeout_seconds, remaining_sec)
        timeout_ms = max(1000, int(per_call_sec * 1000))
        used_calls += 1

        try:
            client = factory(settings.gemini_api_key, timeout_ms)
            interaction = client.interactions.create(
                model=settings.gemini_model,
                input=prompt,
                system_instruction=system_instruction,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema_json,
                },
                store=False,
                timeout=max(1.0, per_call_sec),
            )
            raw_text = getattr(interaction, "output_text", None) or getattr(interaction, "text", None) or ""
            if not raw_text.strip():
                raise ValueError("Gemini returned an empty response.")
            parsed = schema_cls.model_validate(json.loads(raw_text))
            return parsed, used_calls, None
        except (json.JSONDecodeError, ValidationError, ValueError) as exc:
            logger.warning("Gemini returned invalid structured payload: %s", type(exc).__name__)
            last_reason = "invalid structured AI output"
            break
        except Exception as exc:
            logger.warning("Gemini call error (%s)", type(exc).__name__)
            if is_non_retryable_error(exc):
                last_reason = "invalid credentials or unsupported model"
                break
            if is_transient_error(exc) and attempt == 0 and (effective_deadline - time.monotonic()) >= 1.0:
                last_reason = "transient AI timeout or rate limit"
                continue
            last_reason = "transient AI failure after retry" if attempt > 0 else "AI request error"
            break

    return None, used_calls, last_reason
