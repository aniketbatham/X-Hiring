"""SQLite-backed CRUD and stage analytics for tracked applications."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.db import APPLICATION_STATUSES, get_connection, init_db
from app.schemas import (
    ApplicationAnalytics,
    ApplicationCreate,
    ApplicationListResponse,
    ApplicationResponse,
    ApplicationUpdate,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _row_to_application(row: Any) -> ApplicationResponse:
    return ApplicationResponse(
        id=int(row["id"]),
        company=str(row["company"]),
        role=str(row["role"]),
        status=row["status"],
        match_score=float(row["match_score"]) if row["match_score"] is not None else None,
        notes=str(row["notes"]),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
    )


def list_applications(
    db_path: Path | None = None,
    user_id: int = 1,
) -> ApplicationListResponse:
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, company, role, status, match_score, notes, created_at, updated_at
            FROM applications
            WHERE user_id = ?
            ORDER BY updated_at DESC, id DESC
            """,
            (user_id,),
        ).fetchall()

    items = [_row_to_application(row) for row in rows]
    by_status: dict[str, int] = {status: 0 for status in APPLICATION_STATUSES}
    for item in items:
        by_status[item.status] = by_status.get(item.status, 0) + 1

    return ApplicationListResponse(
        items=items,
        analytics=ApplicationAnalytics(total=len(items), by_status=by_status),
    )


def create_application(
    payload: ApplicationCreate,
    db_path: Path | None = None,
    user_id: int = 1,
) -> ApplicationResponse:
    init_db(db_path)
    now = _utc_now_iso()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO applications (user_id, company, role, status, match_score, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                payload.company,
                payload.role,
                payload.status,
                payload.match_score,
                payload.notes,
                now,
                now,
            ),
        )
        new_id = cursor.lastrowid
        row = conn.execute(
            """
            SELECT id, company, role, status, match_score, notes, created_at, updated_at
            FROM applications
            WHERE id = ?
            """,
            (new_id,),
        ).fetchone()
    return _row_to_application(row)


def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    db_path: Path | None = None,
    user_id: int = 1,
) -> ApplicationResponse | None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        existing = conn.execute(
            """
            SELECT id, company, role, status, match_score, notes, created_at, updated_at
            FROM applications
            WHERE id = ? AND user_id = ?
            """,
            (app_id, user_id),
        ).fetchone()
        if existing is None:
            return None

        updates = payload.model_dump(exclude_unset=True)
        company = updates.get("company", existing["company"])
        role = updates.get("role", existing["role"])
        status = updates.get("status", existing["status"])
        match_score = (
            updates["match_score"] if "match_score" in updates else existing["match_score"]
        )
        notes = updates.get("notes", existing["notes"])
        updated_at = _utc_now_iso()

        conn.execute(
            """
            UPDATE applications
            SET company = ?, role = ?, status = ?, match_score = ?, notes = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (company, role, status, match_score, notes, updated_at, app_id, user_id),
        )
        updated_row = conn.execute(
            """
            SELECT id, company, role, status, match_score, notes, created_at, updated_at
            FROM applications
            WHERE id = ?
            """,
            (app_id,),
        ).fetchone()
    return _row_to_application(updated_row)


def delete_application(
    app_id: int,
    db_path: Path | None = None,
    user_id: int = 1,
) -> bool:
    init_db(db_path)
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM applications WHERE id = ? AND user_id = ?",
            (app_id, user_id),
        )
        return cursor.rowcount > 0
