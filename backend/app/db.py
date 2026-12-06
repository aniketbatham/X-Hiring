"""SQLite and Supabase Postgres persistence helpers and schema initialization."""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from app.config import get_settings

APPLICATION_STATUSES = ("Saved", "Applied", "Interviewing", "Offer", "Rejected")

_PG_ID_TABLES = ("users", "applications", "copilot_notifications")


def _translate_sql_for_postgres(sql: str, dollar_params: bool = False) -> tuple[str, bool]:
    """Translate SQLite '?' placeholders and 'INSERT OR IGNORE' to Postgres syntax."""
    if dollar_params:
        idx = 0

        def _repl(_match: re.Match[str]) -> str:
            nonlocal idx
            idx += 1
            return f"${idx}"

        translated = re.sub(r"\?", _repl, sql)
    else:
        translated = sql.replace("?", "%s")

    if "INSERT OR IGNORE INTO" in translated.upper():
        translated = re.sub(r"INSERT\s+OR\s+IGNORE\s+INTO", "INSERT INTO", translated, flags=re.IGNORECASE)
        if "ON CONFLICT" not in translated.upper():
            translated = f"{translated.rstrip().rstrip(';')} ON CONFLICT DO NOTHING"

    wants_id = False
    upper = translated.lstrip().upper()
    if upper.startswith("INSERT INTO ") and "RETURNING" not in upper and "ON CONFLICT DO NOTHING" not in upper:
        for tbl in _PG_ID_TABLES:
            if re.match(rf"INSERT\s+INTO\s+{tbl}\b", translated.lstrip(), flags=re.IGNORECASE):
                translated = f"{translated.rstrip().rstrip(';')} RETURNING id"
                wants_id = True
                break
    return translated, wants_id


class _PostgresCursorWrapper:
    def __init__(self, cur: Any, lastrowid: int | None = None) -> None:
        self._cur = cur
        self.lastrowid = lastrowid
        self.rowcount = getattr(cur, "rowcount", 0)

    def fetchone(self) -> Any:
        return self._cur.fetchone()

    def fetchall(self) -> list[Any]:
        return self._cur.fetchall()


class _PostgresConnectionWrapper:
    is_postgres = True

    def __init__(self, pg_conn: Any) -> None:
        self._conn = pg_conn

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> _PostgresCursorWrapper:
        translated, wants_id = _translate_sql_for_postgres(sql)
        cur = self._conn.cursor()
        cur.execute(translated, params)
        lastrowid = None
        if wants_id:
            row = cur.fetchone()
            if row is not None:
                lastrowid = int(row["id"])
        return _PostgresCursorWrapper(cur, lastrowid=lastrowid)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()


class _BridgeCursorWrapper:
    def __init__(self, rows: list[dict[str, Any]], rowcount: int, lastrowid: int | None = None) -> None:
        self._rows = rows
        self.rowcount = rowcount
        self.lastrowid = lastrowid

    def fetchone(self) -> dict[str, Any] | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[dict[str, Any]]:
        return list(self._rows)


class _SupabaseBridgeConnection:
    """Executes parameterized SQL against Supabase via the x-hiring-db Edge Function."""

    def __init__(self, bridge_url: str, bridge_secret: str) -> None:
        self._url = bridge_url
        self._secret = bridge_secret

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()) -> _BridgeCursorWrapper:
        import httpx

        translated, wants_id = _translate_sql_for_postgres(sql, dollar_params=True)
        resp = httpx.post(
            self._url,
            headers={
                "Content-Type": "application/json",
                "x-bridge-secret": self._secret,
            },
            json={"sql": translated, "params": list(params)},
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()
        if "error" in data:
            raise RuntimeError(str(data["error"]))
        first = (data.get("results") or [{}])[0]
        rows = first.get("rows") or []
        count = int(first.get("count") or 0)
        lastrowid = None
        if wants_id and rows and "id" in rows[0]:
            lastrowid = int(rows[0]["id"])
        return _BridgeCursorWrapper(rows=rows, rowcount=count, lastrowid=lastrowid)

    def commit(self) -> None:
        return None

    def rollback(self) -> None:
        return None

    def close(self) -> None:
        return None


def resolve_db_path(db_path: Path | None = None) -> Path:
    path = db_path if db_path is not None else get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[Any]:
    settings = get_settings()
    if db_path is None and settings.database_url:
        import psycopg
        from psycopg.rows import dict_row

        pg_conn = psycopg.connect(settings.database_url, row_factory=dict_row, prepare_threshold=None)
        wrapped = _PostgresConnectionWrapper(pg_conn)
        try:
            yield wrapped
            wrapped.commit()
        except Exception:
            wrapped.rollback()
            raise
        finally:
            wrapped.close()
        return

    if db_path is None and settings.supabase_bridge_url and settings.supabase_bridge_secret:
        bridge = _SupabaseBridgeConnection(
            bridge_url=settings.supabase_bridge_url,
            bridge_secret=settings.supabase_bridge_secret,
        )
        try:
            yield bridge
        finally:
            bridge.close()
        return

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
    settings = get_settings()
    if db_path is None and (
        settings.database_url or (settings.supabase_bridge_url and settings.supabase_bridge_secret)
    ):
        # Supabase Postgres schema is managed via migrations.
        return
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
