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


def init_db(db_path: Path | None = None) -> None:
    """Create application and mission tables idempotently."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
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
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS missions (
                mission_id TEXT PRIMARY KEY,
                objective TEXT NOT NULL,
                execution_mode TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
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
        cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(qualification_profiles)").fetchall()
        }
        if "automation_mode" not in cols:
            conn.execute(
                "ALTER TABLE qualification_profiles ADD COLUMN automation_mode TEXT NOT NULL DEFAULT 'review_first'"
            )
        if "preferred_experience_level" not in cols:
            conn.execute(
                "ALTER TABLE qualification_profiles ADD COLUMN preferred_experience_level TEXT NOT NULL DEFAULT 'All'"
            )
        if "priority_companies" not in cols:
            conn.execute(
                "ALTER TABLE qualification_profiles ADD COLUMN priority_companies TEXT NOT NULL DEFAULT ''"
            )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS copilot_notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opportunity_id TEXT NOT NULL UNIQUE,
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
                updated_at TEXT NOT NULL
            )
            """
        )
        notif_cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(copilot_notifications)").fetchall()
        }
        if "is_priority_company" not in notif_cols:
            conn.execute(
                "ALTER TABLE copilot_notifications ADD COLUMN is_priority_company INTEGER NOT NULL DEFAULT 0"
            )
