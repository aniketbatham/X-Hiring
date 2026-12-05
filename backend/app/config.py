"""Runtime configuration loader for HireTrack AI backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_AI_TIMEOUT_SECONDS = 10.0


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment / backend/.env."""

    gemini_api_key: str
    gemini_model: str
    ai_enabled: bool
    ai_timeout_seconds: float


def _parse_bool(raw: str | None, default: bool = False) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _parse_timeout(raw: str | None, default: float = DEFAULT_AI_TIMEOUT_SECONDS) -> float:
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw.strip())
    except ValueError:
        return default
    return max(1.0, min(value, 30.0))


def get_settings() -> Settings:
    """Load settings without mutating or logging secret values."""
    env_path = BACKEND_DIR / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)

    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL,
        ai_enabled=_parse_bool(os.getenv("AI_ENABLED"), default=False),
        ai_timeout_seconds=_parse_timeout(os.getenv("AI_TIMEOUT_SECONDS")),
    )
