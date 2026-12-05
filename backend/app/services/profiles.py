"""User authentication, signed bearer tokens, and profile persistence."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.schemas import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthResponse,
    ProfileStats,
    ProfileUpdateRequest,
    UserProfileResponse,
)
from app.services.skills import extract_skills


class AuthError(ValueError):
    """Raised on invalid credentials, duplicate email, or invalid token."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _auth_secret() -> bytes:
    raw = os.getenv("AUTH_SECRET") or os.getenv("GEMINI_API_KEY") or "x-hiring-local-dev-secret"
    return hashlib.sha256(raw.encode("utf-8")).digest()


def _hash_password(password: str, salt: str | None = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 120_000)
    return f"{salt_hex}${derived.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    candidate = _hash_password(password, salt_hex).split("$", 1)[1]
    return hmac.compare_digest(candidate, expected_hex)


def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64_decode(token_part: str) -> bytes:
    padding = "=" * (-len(token_part) % 4)
    return base64.urlsafe_b64decode(token_part + padding)


def create_access_token(user_id: int, email: str, full_name: str = "", days_valid: int = 30) -> str:
    """Create an HMAC-SHA256 signed bearer token."""
    exp = int((datetime.now(timezone.utc) + timedelta(days=days_valid)).timestamp())
    payload = json.dumps(
        {"sub": user_id, "email": email, "name": full_name, "exp": exp},
        separators=(",", ":"),
    ).encode("utf-8")
    encoded_payload = _b64_encode(payload)
    sig = hmac.new(_auth_secret(), encoded_payload.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded_payload}.{_b64_encode(sig)}"


def verify_access_token_claims(token: str) -> dict[str, object]:
    """Verify an HMAC-SHA256 bearer token and return its claims."""
    try:
        encoded_payload, encoded_sig = token.strip().split(".", 1)
    except ValueError as exc:
        raise AuthError("Invalid authentication token.") from exc

    expected_sig = hmac.new(_auth_secret(), encoded_payload.encode("ascii"), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64_encode(expected_sig), encoded_sig):
        raise AuthError("Invalid authentication token signature.")

    try:
        payload = json.loads(_b64_decode(encoded_payload).decode("utf-8"))
        user_id = int(payload["sub"])
        exp = int(payload["exp"])
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        raise AuthError("Malformed authentication token.") from exc

    if exp < int(datetime.now(timezone.utc).timestamp()):
        raise AuthError("Session expired. Please sign in again.")
    return {
        "user_id": user_id,
        "email": str(payload.get("email", "")),
        "name": str(payload.get("name", "")),
    }


def verify_access_token(token: str) -> int:
    """Verify an HMAC-SHA256 bearer token and return the user_id."""
    return int(verify_access_token_claims(token)["user_id"])


def _normalize_skills(raw_skills: list[str]) -> list[str]:
    if not raw_skills:
        return []
    joined = ", ".join(s.strip() for s in raw_skills if s and s.strip())
    extracted = extract_skills(joined)
    seen: set[str] = set()
    merged: list[str] = []
    for item in [*extracted, *(s.strip() for s in raw_skills if s and s.strip())]:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            merged.append(item)
    return merged[:40]


def _load_stats(conn: sqlite3.Connection, user_id: int) -> ProfileStats:
    app_row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Interviewing' THEN 1 ELSE 0 END) AS interviewing,
            SUM(CASE WHEN status = 'Offer' THEN 1 ELSE 0 END) AS offers
        FROM applications
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()
    mission_row = conn.execute(
        "SELECT COUNT(*) AS total FROM missions WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    notif_row = conn.execute(
        "SELECT COUNT(*) AS total FROM copilot_notifications WHERE user_id = ? AND status = 'unread_pending'",
        (user_id,),
    ).fetchone()
    return ProfileStats(
        applications_count=int(app_row["total"] or 0) if app_row else 0,
        interviewing_count=int(app_row["interviewing"] or 0) if app_row else 0,
        offers_count=int(app_row["offers"] or 0) if app_row else 0,
        missions_count=int(mission_row["total"] or 0) if mission_row else 0,
        unread_notifications=int(notif_row["total"] or 0) if notif_row else 0,
    )


def _row_to_profile(conn: sqlite3.Connection, row: sqlite3.Row) -> UserProfileResponse:
    try:
        skills = json.loads(row["skills_json"])
        if not isinstance(skills, list):
            skills = []
    except json.JSONDecodeError:
        skills = []

    return UserProfileResponse(
        id=int(row["id"]),
        email=row["email"],
        full_name=row["full_name"],
        headline=row["headline"],
        degree=row["degree"],
        graduation_year=row["graduation_year"],
        location=row["location"],
        bio=row["bio"],
        skills=[str(s) for s in skills],
        target_roles=row["target_roles"],
        projects_summary=row["projects_summary"],
        min_match_score=float(row["min_match_score"]),
        automation_mode=row["automation_mode"],
        portfolio_url=row["portfolio_url"],
        github_url=row["github_url"],
        linkedin_url=row["linkedin_url"],
        avatar_color=row["avatar_color"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        stats=_load_stats(conn, int(row["id"])),
    )


def _sync_user_copilot_profile(conn: sqlite3.Connection, user_row: sqlite3.Row) -> None:
    """Keep user_qualification_profiles in sync with the user's profile."""
    conn.execute(
        """
        INSERT INTO user_qualification_profiles (
            user_id, full_name, degree, graduation_year, recognized_skills_json,
            projects_summary, target_roles, preferred_location, min_match_score,
            automation_mode, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            full_name = excluded.full_name,
            degree = excluded.degree,
            graduation_year = excluded.graduation_year,
            recognized_skills_json = excluded.recognized_skills_json,
            projects_summary = excluded.projects_summary,
            target_roles = excluded.target_roles,
            preferred_location = excluded.preferred_location,
            min_match_score = excluded.min_match_score,
            automation_mode = excluded.automation_mode,
            updated_at = excluded.updated_at
        """,
        (
            int(user_row["id"]),
            user_row["full_name"],
            user_row["degree"] or "B.S. Computer Science",
            user_row["graduation_year"] or "2026",
            user_row["skills_json"],
            user_row["projects_summary"],
            user_row["target_roles"],
            user_row["location"] or "All",
            float(user_row["min_match_score"]),
            user_row["automation_mode"],
            user_row["updated_at"],
        ),
    )


def register_user(payload: AuthRegisterRequest, db_path: Path | None = None) -> AuthResponse:
    from app.db import get_connection, init_db

    init_db(db_path)
    now = _utc_now()
    skills = _normalize_skills(payload.skills)
    password_hash = _hash_password(payload.password)

    with get_connection(db_path) as conn:
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (payload.email,)).fetchone()
        if existing is not None:
            raise AuthError("An account with this email already exists.")

        cursor = conn.execute(
            """
            INSERT INTO users (
                email, password_hash, full_name, headline, degree, graduation_year,
                location, bio, skills_json, target_roles, projects_summary,
                min_match_score, automation_mode, portfolio_url, github_url,
                linkedin_url, avatar_color, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?, '', 50.0, 'review_first', '', '', '', '#6d28d9', ?, ?)
            """,
            (
                payload.email,
                password_hash,
                payload.full_name,
                payload.headline or "Candidate on X Hiring",
                payload.degree,
                payload.graduation_year,
                payload.location or "All",
                json.dumps(skills),
                payload.target_roles,
                now,
                now,
            ),
        )
        user_id = int(cursor.lastrowid)
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        assert row is not None
        _sync_user_copilot_profile(conn, row)
        profile = _row_to_profile(conn, row)
        token = create_access_token(profile.id, profile.email, profile.full_name)
        return AuthResponse(token=token, user=profile)


def authenticate_user(payload: AuthLoginRequest, db_path: Path | None = None) -> AuthResponse:
    from app.db import get_connection, init_db

    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (payload.email,)).fetchone()
        if row is None or not _verify_password(payload.password, row["password_hash"]):
            raise AuthError("Invalid email or password.")
        profile = _row_to_profile(conn, row)
        token = create_access_token(profile.id, profile.email, profile.full_name)
        return AuthResponse(token=token, user=profile)


def get_or_create_demo_user(db_path: Path | None = None) -> AuthResponse:
    """Return a ready-to-use demo candidate profile for 1-click exploration."""
    from app.db import get_connection, init_db

    init_db(db_path)
    demo_email = "alex.chen@xhiring.dev"
    now = _utc_now()
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?", (demo_email,)).fetchone()
        if row is None:
            demo_skills = ["Python", "FastAPI", "React", "TypeScript", "SQL", "Docker", "PyTorch"]
            cursor = conn.execute(
                """
                INSERT INTO users (
                    email, password_hash, full_name, headline, degree, graduation_year,
                    location, bio, skills_json, target_roles, projects_summary,
                    min_match_score, automation_mode, portfolio_url, github_url,
                    linkedin_url, avatar_color, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 55.0, 'review_first', ?, ?, ?, '#6d28d9', ?, ?)
                """,
                (
                    demo_email,
                    _hash_password("xhiring-demo-2026"),
                    "Alex Chen",
                    "CS Senior • AI & Full-Stack Engineering",
                    "B.S. Computer Science",
                    "2026",
                    "Remote",
                    "Building deterministic AI career tools, FastAPI microservices, and React web apps.",
                    json.dumps(demo_skills),
                    "AI Engineer Intern, Backend Engineer, Full-Stack Developer",
                    "Built X Hiring deterministic resume-to-role matching engine with FastAPI, SQLite, React, and TypeScript.",
                    "https://x-hiring.vercel.app",
                    "https://github.com/alexchen",
                    "https://linkedin.com/in/alexchen",
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM users WHERE id = ?", (int(cursor.lastrowid),)).fetchone()
            assert row is not None
            _sync_user_copilot_profile(conn, row)
        profile = _row_to_profile(conn, row)
        token = create_access_token(profile.id, profile.email, profile.full_name)
        return AuthResponse(token=token, user=profile)


def get_or_rehydrate_user_profile(
    user_id: int,
    email: str = "",
    full_name: str = "",
    db_path: Path | None = None,
) -> UserProfileResponse | None:
    """Return user profile keyed by email (or id), rehydrating if a cold serverless instance lost /tmp DB."""
    from app.db import get_connection, init_db

    init_db(db_path)
    with get_connection(db_path) as conn:
        row = None
        if email:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row is None and not email:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None and email:
            now = _utc_now()
            conn.execute(
                """
                INSERT OR IGNORE INTO users (
                    email, password_hash, full_name, headline, degree, graduation_year,
                    location, bio, skills_json, target_roles, projects_summary,
                    min_match_score, automation_mode, portfolio_url, github_url,
                    linkedin_url, avatar_color, created_at, updated_at
                )
                VALUES (?, '!rehydrated!', ?, 'Candidate on X Hiring', '', '', 'All', '', '[]', '', '', 50.0, 'review_first', '', '', '', '#6d28d9', ?, ?)
                """,
                (email, full_name or email.split("@", 1)[0], now, now),
            )
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if row is None:
            return None
        return _row_to_profile(conn, row)


def get_user_profile(user_id: int, db_path: Path | None = None) -> UserProfileResponse | None:
    from app.db import get_connection, init_db

    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            return None
        return _row_to_profile(conn, row)


def update_user_profile(
    user_id: int,
    payload: ProfileUpdateRequest,
    db_path: Path | None = None,
    fallback_email: str = "",
) -> UserProfileResponse | None:
    from app.db import get_connection, init_db

    init_db(db_path)
    now = _utc_now()
    skills = _normalize_skills(payload.skills)

    with get_connection(db_path) as conn:
        existing = None
        if fallback_email:
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (fallback_email,)).fetchone()
        else:
            existing = conn.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
        if existing is None:
            if not fallback_email:
                return None
            conn.execute(
                """
                INSERT OR IGNORE INTO users (
                    email, password_hash, full_name, headline, degree, graduation_year,
                    location, bio, skills_json, target_roles, projects_summary,
                    min_match_score, automation_mode, portfolio_url, github_url,
                    linkedin_url, avatar_color, created_at, updated_at
                )
                VALUES (?, '!rehydrated!', ?, '', '', '', 'All', '', '[]', '', '', 50.0, 'review_first', '', '', '', '#6d28d9', ?, ?)
                """,
                (fallback_email, payload.full_name, now, now),
            )
            existing = conn.execute("SELECT id FROM users WHERE email = ?", (fallback_email,)).fetchone()
        target_id = int(existing["id"]) if existing is not None else user_id
        conn.execute(
            """
            UPDATE users
            SET full_name = ?, headline = ?, degree = ?, graduation_year = ?,
                location = ?, bio = ?, skills_json = ?, target_roles = ?,
                projects_summary = ?, min_match_score = ?, automation_mode = ?,
                portfolio_url = ?, github_url = ?, linkedin_url = ?,
                avatar_color = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                payload.full_name,
                payload.headline.strip(),
                payload.degree.strip(),
                payload.graduation_year.strip(),
                payload.location.strip() or "All",
                payload.bio.strip(),
                json.dumps(skills),
                payload.target_roles.strip(),
                payload.projects_summary.strip(),
                float(payload.min_match_score),
                payload.automation_mode,
                payload.portfolio_url.strip(),
                payload.github_url.strip(),
                payload.linkedin_url.strip(),
                payload.avatar_color.strip() or "#6d28d9",
                now,
                target_id,
            ),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (target_id,)).fetchone()
        assert row is not None
        _sync_user_copilot_profile(conn, row)
        return _row_to_profile(conn, row)
