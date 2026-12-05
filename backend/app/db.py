"""SQLite persistence helpers and schema initialization."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import get_settings

APPLICATION_STATUSES = ("Saved", "Applied", "Interviewing", "Offer", "Rejected")


def resolve_db_path(db_path: Path | None = None) -> Path:
    path = db_path if db_path is not None else get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    resolved = resolve_db_path(db_path)
    conn = sqlite3.connect(str(resolved), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db(db_path: Path | None = None) -> None:
    """Create application, profile, and mission tables idempotently."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                headline TEXT NOT NULL DEFAULT '',
                degree TEXT NOT NULL DEFAULT '',
                graduation_year TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT 'All',
                bio TEXT NOT NULL DEFAULT '',
                skills_json TEXT NOT NULL DEFAULT '[]',
                target_roles TEXT NOT NULL DEFAULT '',
                projects_summary TEXT NOT NULL DEFAULT '',
                min_match_score REAL NOT NULL DEFAULT 50.0,
                automation_mode TEXT NOT NULL DEFAULT 'review_first',
                portfolio_url TEXT NOT NULL DEFAULT '',
                github_url TEXT NOT NULL DEFAULT '',
                linkedin_url TEXT NOT NULL DEFAULT '',
                avatar_color TEXT NOT NULL DEFAULT '#6d28d9',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                status TEXT NOT NULL CHECK (
                    status IN ('Saved', 'Applied', 'Interviewing', 'Offer', 'Rejected')
                ),
                match_score REAL NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(conn, "applications", "user_id", "INTEGER NOT NULL DEFAULT 1")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS missions (
                mission_id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL DEFAULT 1,
                objective TEXT NOT NULL,
                execution_mode TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(conn, "missions", "user_id", "INTEGER NOT NULL DEFAULT 1")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS mission_actions (
                action_id TEXT PRIMARY KEY,
                mission_id TEXT NOT NULL,
                tool_name TEXT NOT NULL,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                match_score REAL NULL,
                notes TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL CHECK (status IN ('pending', 'approved', 'rejected')),
                application_id INTEGER NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (mission_id) REFERENCES missions(mission_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS qualification_profiles (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                full_name TEXT NOT NULL,
                degree TEXT NOT NULL,
                graduation_year TEXT NOT NULL,
                recognized_skills_json TEXT NOT NULL,
                projects_summary TEXT NOT NULL DEFAULT '',
                target_roles TEXT NOT NULL DEFAULT '',
                preferred_location TEXT NOT NULL DEFAULT 'All',
                preferred_experience_level TEXT NOT NULL DEFAULT 'All',
                priority_companies TEXT NOT NULL DEFAULT '',
                min_match_score REAL NOT NULL DEFAULT 50.0,
                automation_mode TEXT NOT NULL DEFAULT 'review_first',
                updated_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(
            conn,
            "qualification_profiles",
            "automation_mode",
            "TEXT NOT NULL DEFAULT 'review_first'",
        )
        _ensure_column(
            conn,
            "qualification_profiles",
            "preferred_experience_level",
            "TEXT NOT NULL DEFAULT 'All'",
        )
        _ensure_column(
            conn,
            "qualification_profiles",
            "priority_companies",
            "TEXT NOT NULL DEFAULT ''",
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_qualification_profiles (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT NOT NULL,
                degree TEXT NOT NULL,
                graduation_year TEXT NOT NULL,
                recognized_skills_json TEXT NOT NULL,
                projects_summary TEXT NOT NULL DEFAULT '',
                target_roles TEXT NOT NULL DEFAULT '',
                preferred_location TEXT NOT NULL DEFAULT 'All',
                preferred_experience_level TEXT NOT NULL DEFAULT 'All',
                priority_companies TEXT NOT NULL DEFAULT '',
                min_match_score REAL NOT NULL DEFAULT 50.0,
                automation_mode TEXT NOT NULL DEFAULT 'review_first',
                updated_at TEXT NOT NULL
            )
            """
        )
        _ensure_column(
            conn,
            "user_qualification_profiles",
            "preferred_experience_level",
            "TEXT NOT NULL DEFAULT 'All'",
        )
        _ensure_column(
            conn,
            "user_qualification_profiles",
            "priority_companies",
            "TEXT NOT NULL DEFAULT ''",
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS copilot_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL DEFAULT 1,
                opportunity_id TEXT NOT NULL,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                match_score REAL NOT NULL,
                matched_skills_json TEXT NOT NULL,
                missing_skills_json TEXT NOT NULL,
                tailored_resume_md TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('unread_pending', 'applied', 'dismissed')),
                is_priority_company INTEGER NOT NULL DEFAULT 0,
                application_id INTEGER NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, opportunity_id)
            )
            """
        )
        _ensure_column(conn, "copilot_notifications", "user_id", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(conn, "copilot_notifications", "is_priority_company", "INTEGER NOT NULL DEFAULT 0")
        # Reserve id=1 for guest/unauthenticated workspace so registered users start at id >= 2
        conn.execute(
            """
            INSERT OR IGNORE INTO users (
                id, email, password_hash, full_name, headline, degree, graduation_year,
                location, bio, skills_json, target_roles, projects_summary,
                min_match_score, automation_mode, portfolio_url, github_url,
                linkedin_url, avatar_color, created_at, updated_at
            )
            VALUES (
                1, 'guest@xhiring.local', '!guest!', 'Guest Workspace', '', '', '',
                'All', '', '[]', '', '', 50.0, 'review_first', '', '', '', '#6d28d9',
                '1970-01-01T00:00:00+00:00', '1970-01-01T00:00:00+00:00'
            )
            """
        )
