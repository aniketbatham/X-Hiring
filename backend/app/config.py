"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = (
    Path("/tmp/hiretrack.db")
    if os.getenv("VERCEL")
    else BASE_DIR / "data" / "hiretrack.db"
)


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for HireTrack AI."""

    service_name: str
    db_path: Path
    ai_enabled: bool
    gemini_model: str
    ai_timeout_seconds: float
    gemini_api_key: str | None
    openrouter_api_key: str | None = None
    openrouter_model: str = "openrouter/free"
    database_url: str | None = None
    supabase_bridge_url: str | None = None
    supabase_bridge_secret: str | None = None


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def get_settings() -> Settings:
    """Read runtime configuration without exposing or logging secrets."""
    env_file = BASE_DIR / ".env"
    if env_file.exists():
        load_dotenv(env_file, override=False)

    raw_db = os.getenv("HIRETRACK_DB_PATH")
    if raw_db:
        db_path = Path(raw_db)
    elif os.getenv("VERCEL"):
        db_path = Path("/tmp/hiretrack.db")
    else:
        db_path = DEFAULT_DB_PATH
    timeout_raw = os.getenv("AI_TIMEOUT_SECONDS", "10")
    try:
        timeout = max(1.0, float(timeout_raw))
    except ValueError:
        timeout = 10.0

    raw_gemini_key = os.getenv("GEMINI_API_KEY") or None
    raw_openrouter_key = os.getenv("OPENROUTER_API_KEY") or None
    if raw_gemini_key and raw_gemini_key.startswith("sk-or-") and not raw_openrouter_key:
        raw_openrouter_key = raw_gemini_key
        raw_gemini_key = None

    return Settings(
        service_name="hiretrack-ai",
        db_path=db_path,
        ai_enabled=_parse_bool(os.getenv("AI_ENABLED"), default=False),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite",
        ai_timeout_seconds=timeout,
        gemini_api_key=raw_gemini_key,
        openrouter_api_key=raw_openrouter_key,
        openrouter_model=os.getenv("OPENROUTER_MODEL", "openrouter/free").strip()
        or "openrouter/free",
        database_url=(os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DB_URL") or None)
        if not raw_db
        else None,
        supabase_bridge_url=(os.getenv("SUPABASE_DB_BRIDGE_URL") or None)
        if not raw_db
        else None,
        supabase_bridge_secret=(os.getenv("SUPABASE_DB_BRIDGE_SECRET") or None)
        if not raw_db
        else None,
    )
