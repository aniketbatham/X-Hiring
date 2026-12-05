"""Smart Qualification Copilot (auto-tailored resume drafts + notifications) & Interview Confidence Coach."""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.db import get_connection, init_db
from app.schemas import (
    ApplicationDetailResponse,
    ApplicationResponse,
    CommunicationTipItem,
    CopilotNotificationActionResponse,
    CopilotNotificationItem,
    CopilotScanRequest,
    CopilotScanResponse,
    InterviewPrepRequest,
    InterviewPrepResponse,
    KnowledgeBoosterItem,
    OpportunityItem,
    QualificationProfileRequest,
    QualificationProfileResponse,
    TechnicalQuestionItem,
)
from app.services.gemini_client import call_structured_interaction
from app.services.matcher import compute_match
from app.services.opportunities import DEMO_OPPORTUNITIES
from app.services.skills import extract_skills


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_qualification_profile(
    payload: QualificationProfileRequest,
    db_path: Path | None = None,
    user_id: int = 1,
) -> QualificationProfileResponse:
    """Persist student qualification profile with deterministically extracted canonical skills."""
    init_db(db_path)
    recognized = extract_skills(payload.skills_input)
    now = _utc_now_iso()
    pref_loc = payload.preferred_location.strip() or "All"
    pref_exp = payload.preferred_experience_level.strip() or "All"
    prio_co = payload.priority_companies.strip()
    with get_connection(db_path) as conn:
        if user_id == 1:
            conn.execute(
                """
                INSERT INTO qualification_profiles (
                    id, full_name, degree, graduation_year, recognized_skills_json,
                    projects_summary, target_roles, preferred_location,
                    preferred_experience_level, priority_companies, min_match_score,
                    automation_mode, updated_at
                )
                VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    full_name = excluded.full_name,
                    degree = excluded.degree,
                    graduation_year = excluded.graduation_year,
                    recognized_skills_json = excluded.recognized_skills_json,
                    projects_summary = excluded.projects_summary,
                    target_roles = excluded.target_roles,
                    preferred_location = excluded.preferred_location,
                    preferred_experience_level = excluded.preferred_experience_level,
                    priority_companies = excluded.priority_companies,
                    min_match_score = excluded.min_match_score,
                    automation_mode = excluded.automation_mode,
                    updated_at = excluded.updated_at
                """,
                (
                    payload.full_name,
                    payload.degree,
                    payload.graduation_year,
                    json.dumps(recognized),
                    payload.projects_summary.strip(),
                    payload.target_roles.strip(),
                    pref_loc,
                    pref_exp,
                    prio_co,
                    float(payload.min_match_score),
                    payload.automation_mode,
                    now,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO user_qualification_profiles (
                    user_id, full_name, degree, graduation_year, recognized_skills_json,
                    projects_summary, target_roles, preferred_location,
                    preferred_experience_level, priority_companies, min_match_score,
                    automation_mode, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    full_name = excluded.full_name,
                    degree = excluded.degree,
                    graduation_year = excluded.graduation_year,
                    recognized_skills_json = excluded.recognized_skills_json,
                    projects_summary = excluded.projects_summary,
                    target_roles = excluded.target_roles,
                    preferred_location = excluded.preferred_location,
                    preferred_experience_level = excluded.preferred_experience_level,
                    priority_companies = excluded.priority_companies,
                    min_match_score = excluded.min_match_score,
                    automation_mode = excluded.automation_mode,
                    updated_at = excluded.updated_at
                """,
                (
                    user_id,
                    payload.full_name,
                    payload.degree,
                    payload.graduation_year,
                    json.dumps(recognized),
                    payload.projects_summary.strip(),
                    payload.target_roles.strip(),
                    pref_loc,
                    pref_exp,
                    prio_co,
                    float(payload.min_match_score),
                    payload.automation_mode,
                    now,
                ),
            )
            conn.execute(
                """
                UPDATE users
                SET full_name = ?, degree = ?, graduation_year = ?, skills_json = ?,
                    projects_summary = ?, target_roles = ?, location = ?,
                    min_match_score = ?, automation_mode = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    payload.full_name,
                    payload.degree,
                    payload.graduation_year,
                    json.dumps(recognized),
                    payload.projects_summary.strip(),
                    payload.target_roles.strip(),
                    pref_loc,
                    float(payload.min_match_score),
                    payload.automation_mode,
                    now,
                    user_id,
                ),
            )
    return QualificationProfileResponse(
        full_name=payload.full_name,
        degree=payload.degree,
        graduation_year=payload.graduation_year,
        recognized_skills=recognized,
        projects_summary=payload.projects_summary.strip(),
        target_roles=payload.target_roles.strip(),
        preferred_location=pref_loc,
        preferred_experience_level=pref_exp,
        priority_companies=prio_co,
        min_match_score=float(payload.min_match_score),
        automation_mode=payload.automation_mode,
        updated_at=now,
    )


def get_qualification_profile(
    db_path: Path | None = None,
    user_id: int = 1,
) -> QualificationProfileResponse | None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT full_name, degree, graduation_year, recognized_skills_json,
                   projects_summary, target_roles, preferred_location,
                   preferred_experience_level, priority_companies, min_match_score,
                   automation_mode, updated_at
            FROM user_qualification_profiles
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
        if row is None and user_id == 1:
            row = conn.execute(
                """
                SELECT full_name, degree, graduation_year, recognized_skills_json,
                       projects_summary, target_roles, preferred_location,
                       preferred_experience_level, priority_companies, min_match_score,
                       automation_mode, updated_at
                FROM qualification_profiles
                WHERE id = 1
                """
            ).fetchone()
    if row is None:
        return None
    return QualificationProfileResponse(
        full_name=row["full_name"],
        degree=row["degree"],
        graduation_year=row["graduation_year"],
        recognized_skills=json.loads(row["recognized_skills_json"]),
        projects_summary=row["projects_summary"],
        target_roles=row["target_roles"],
        preferred_location=row["preferred_location"],
        preferred_experience_level=row["preferred_experience_level"],
        priority_companies=row["priority_companies"],
        min_match_score=float(row["min_match_score"]),
        automation_mode=row["automation_mode"],
        updated_at=row["updated_at"],
    )


def build_tailored_resume_draft(
    profile: QualificationProfileResponse,
    company: str,
    role: str,
    match_score: float,
    matched_skills: list[str],
    missing_skills: list[str],
) -> str:
    """Design a truthful tailored resume preview using only verified candidate skills."""
    matched_str = ", ".join(matched_skills) or "core engineering fundamentals"
    project_line = (
        profile.projects_summary
        if profile.projects_summary
        else "Academic & portfolio projects demonstrating end-to-end implementation and testing."
    )
    upskill_line = (
        f"Currently ramping up on: {', '.join(missing_skills)}"
        if missing_skills
        else "All recognized required skills verified in candidate profile."
    )

    return (
        f"# {profile.full_name} — Tailored Resume Draft for {role} at {company}\n\n"
        f"**Education:** {profile.degree} (Class of {profile.graduation_year})\n"
        f"**Target Role Alignment:** {role} ({match_score}% deterministic skill coverage)\n\n"
        f"## Tailored Professional Summary\n"
        f"{profile.degree} candidate targeting {role} at {company}, bringing hands-on experience in "
        f"{matched_str}.\n\n"
        f"## Highlighted Role-Relevant Skills\n"
        f"- Verified matches: {matched_str}\n"
        f"- Additional profile skills: {', '.join(s for s in profile.recognized_skills if s not in matched_skills) or 'N/A'}\n\n"
        f"## Selected Project Evidence\n"
        f"- {project_line}\n\n"
        f"## Honest Readiness Note\n"
        f"- {upskill_line}\n"
    )


def _row_to_notification(row: Any) -> CopilotNotificationItem:
    return CopilotNotificationItem(
        id=int(row["id"]),
        opportunity_id=row["opportunity_id"],
        company=row["company"],
        role=row["role"],
        match_score=float(row["match_score"]),
        matched_skills=json.loads(row["matched_skills_json"]),
        missing_skills=json.loads(row["missing_skills_json"]),
        tailored_resume_md=row["tailored_resume_md"],
        message=row["message"],
        status=row["status"],
        is_priority_company=bool(row["is_priority_company"]),
        application_id=int(row["application_id"]) if row["application_id"] is not None else None,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def list_copilot_notifications(
    db_path: Path | None = None,
    user_id: int = 1,
) -> list[CopilotNotificationItem]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, opportunity_id, company, role, match_score,
                   matched_skills_json, missing_skills_json, tailored_resume_md,
                   message, status, is_priority_company, application_id, created_at, updated_at
            FROM copilot_notifications
            WHERE user_id = ?
            ORDER BY is_priority_company DESC, id DESC
            """,
            (user_id,),
        ).fetchall()
    return [_row_to_notification(r) for r in rows]


def run_copilot_scan(
    payload: CopilotScanRequest,
    db_path: Path | None = None,
    user_id: int = 1,
) -> CopilotScanResponse:
    """Match saved qualification profile against opportunities, tailor resume drafts, and notify."""
    profile = get_qualification_profile(db_path=db_path, user_id=user_id)
    if profile is None:
        raise ValueError("Please save your Qualification Profile before running a Copilot scan.")

    catalog: list[OpportunityItem] = list(DEMO_OPPORTUNITIES)
    if payload.simulated_opportunity is not None:
        sim = payload.simulated_opportunity
        reqs = extract_skills(sim.description)
        weights = {skill: 3.0 for skill in reqs}
        catalog.insert(
            0,
            OpportunityItem(
                id=f"sim-{uuid.uuid4().hex[:8]}",
                is_demo=True,
                company=f"{sim.company.strip()} (Simulated Drop)",
                role=sim.role.strip(),
                requirements=reqs,
                weights=weights,
                experience_level=sim.experience_level.strip() or "Intern",
                location=sim.location.strip() or "Remote",
                description=sim.description.strip(),
            ),
        )

    init_db(db_path)
    new_count = 0
    auto_applied_count = 0
    now = _utc_now_iso()
    is_full_autopilot = profile.automation_mode == "full_autopilot"
    priority_terms = [
        p.strip().lower()
        for p in profile.priority_companies.split(",")
        if p.strip()
    ]

    def _is_priority(job: OpportunityItem) -> bool:
        c_low = job.company.lower()
        return any(term in c_low for term in priority_terms)

    ordered_catalog = sorted(
        catalog,
        key=lambda j: (0 if _is_priority(j) else 1),
    )

    with get_connection(db_path) as conn:
        existing_rows = conn.execute(
            """
            SELECT id, opportunity_id, status, is_priority_company, message
            FROM copilot_notifications
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchall()
        existing_by_opp = {r["opportunity_id"]: r for r in existing_rows}

        for job in ordered_catalog:
            if (
                profile.preferred_location.lower() != "all"
                and job.location.lower() != profile.preferred_location.lower()
            ):
                continue
            if (
                profile.preferred_experience_level.lower() != "all"
                and job.experience_level.lower()
                != profile.preferred_experience_level.lower()
            ):
                continue

            match = compute_match(
                candidate_skills=profile.recognized_skills,
                required_skills=job.requirements,
                weights=job.weights if job.weights else None,
            )
            if match.score is None or match.score < profile.min_match_score:
                continue

            is_prio = _is_priority(job)
            prio_prefix = "[Priority Company] " if is_prio else ""
            tailored_md = build_tailored_resume_draft(
                profile=profile,
                company=job.company,
                role=job.role,
                match_score=match.score,
                matched_skills=match.matched_skills,
                missing_skills=match.missing_skills,
            )

            existing = existing_by_opp.get(job.id)
            if existing is not None:
                existing_id = int(existing["id"])
                existing_status = existing["status"]
                if existing_status == "unread_pending" and is_full_autopilot:
                    notes = (
                        f"{prio_prefix}Auto-applied by X Hiring Autopilot ({match.score}% match) with tailored resume. "
                        f"Interview prep gaps: {', '.join(match.missing_skills) or 'none'}."
                    )
                    cursor = conn.execute(
                        """
                        INSERT INTO applications (user_id, company, role, status, match_score, notes, created_at, updated_at)
                        VALUES (?, ?, ?, 'Applied', ?, ?, ?, ?)
                        """,
                        (user_id, job.company, job.role, float(match.score), notes, now, now),
                    )
                    app_id = int(cursor.lastrowid)
                    new_msg = (
                        f"{prio_prefix}Auto-Applied ({match.score}% match): {job.role} at {job.company} ({job.location}). "
                        "Tailored resume designed & Interview Coach ready."
                    )
                    conn.execute(
                        """
                        UPDATE copilot_notifications
                        SET match_score = ?, matched_skills_json = ?, missing_skills_json = ?,
                            tailored_resume_md = ?, message = ?, status = 'applied',
                            is_priority_company = ?, application_id = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            match.score,
                            json.dumps(match.matched_skills),
                            json.dumps(match.missing_skills),
                            tailored_md,
                            new_msg,
                            1 if is_prio else 0,
                            app_id,
                            now,
                            existing_id,
                        ),
                    )
                    auto_applied_count += 1
                elif bool(existing["is_priority_company"]) != is_prio:
                    msg = str(existing["message"])
                    if is_prio and not msg.startswith("[Priority Company] "):
                        msg = f"[Priority Company] {msg}"
                    elif not is_prio and msg.startswith("[Priority Company] "):
                        msg = msg.removeprefix("[Priority Company] ")
                    conn.execute(
                        """
                        UPDATE copilot_notifications
                        SET is_priority_company = ?, message = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (1 if is_prio else 0, msg, now, existing_id),
                    )
                continue

            notif_status = "unread_pending"
            app_id: int | None = None
            if is_full_autopilot:
                notes = (
                    f"{prio_prefix}Auto-applied by X Hiring Autopilot ({match.score}% match) with tailored resume. "
                    f"Interview prep gaps: {', '.join(match.missing_skills) or 'none'}."
                )
                cursor = conn.execute(
                    """
                    INSERT INTO applications (user_id, company, role, status, match_score, notes, created_at, updated_at)
                    VALUES (?, ?, ?, 'Applied', ?, ?, ?, ?)
                    """,
                    (user_id, job.company, job.role, float(match.score), notes, now, now),
                )
                app_id = int(cursor.lastrowid)
                notif_status = "applied"
                auto_applied_count += 1
                message = (
                    f"{prio_prefix}Auto-Applied ({match.score}% match): {job.role} at {job.company} ({job.location}). "
                    "Tailored resume designed & Interview Coach ready."
                )
            else:
                message = (
                    f"{prio_prefix}New {match.score}% match: {job.role} at {job.company} ({job.location}). "
                    "Tailored resume draft ready — review and click Apply."
                )

            conn.execute(
                """
                INSERT INTO copilot_notifications (
                    user_id, opportunity_id, company, role, match_score,
                    matched_skills_json, missing_skills_json, tailored_resume_md,
                    message, status, is_priority_company, application_id, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user_id,
                    job.id,
                    job.company,
                    job.role,
                    match.score,
                    json.dumps(match.matched_skills),
                    json.dumps(match.missing_skills),
                    tailored_md,
                    message,
                    notif_status,
                    1 if is_prio else 0,
                    app_id,
                    now,
                    now,
                ),
            )
            new_count += 1

    notifications = list_copilot_notifications(db_path=db_path, user_id=user_id)
    unread_count = sum(1 for n in notifications if n.status == "unread_pending")
    return CopilotScanResponse(
        new_notifications=new_count,
        auto_applied_count=auto_applied_count,
        unread_count=unread_count,
        notifications=notifications,
        mode="offline_fallback",
    )


def resolve_copilot_notification(
    notification_id: int,
    decision: str,
    db_path: Path | None = None,
    user_id: int = 1,
) -> CopilotNotificationActionResponse | None:
    """Idempotently approve & apply (creates Applied tracker row) or dismiss a notification."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, opportunity_id, company, role, match_score,
                   matched_skills_json, missing_skills_json, tailored_resume_md,
                   message, status, is_priority_company, application_id, created_at, updated_at
            FROM copilot_notifications
            WHERE id = ? AND user_id = ?
            """,
            (notification_id, user_id),
        ).fetchone()
        if row is None:
            return None

        current_status = row["status"]
        existing_app_id = int(row["application_id"]) if row["application_id"] is not None else None

        if decision == "apply":
            if current_status == "applied":
                app_row = None
                if existing_app_id is not None:
                    app_row = conn.execute(
                        "SELECT id, company, role, status, match_score, notes, created_at, updated_at FROM applications WHERE id = ?",
                        (existing_app_id,),
                    ).fetchone()
                app_obj = (
                    ApplicationResponse(
                        id=int(app_row["id"]),
                        company=app_row["company"],
                        role=app_row["role"],
                        status=app_row["status"],
                        match_score=float(app_row["match_score"])
                        if app_row["match_score"] is not None
                        else None,
                        notes=app_row["notes"],
                        created_at=app_row["created_at"],
                        updated_at=app_row["updated_at"],
                    )
                    if app_row is not None
                    else None
                )
                return CopilotNotificationActionResponse(
                    notification=_row_to_notification(row),
                    already_processed=True,
                    application=app_obj,
                )

            if current_status == "dismissed":
                raise ValueError("Cannot apply to a dismissed notification.")

            now = _utc_now_iso()
            missing = json.loads(row["missing_skills_json"])
            notes = (
                f"Applied via Smart Copilot with tailored resume draft. "
                f"Missing skills to prep: {', '.join(missing) or 'none'}."
            )
            cursor = conn.execute(
                """
                INSERT INTO applications (user_id, company, role, status, match_score, notes, created_at, updated_at)
                VALUES (?, ?, ?, 'Applied', ?, ?, ?, ?)
                """,
                (user_id, row["company"], row["role"], float(row["match_score"]), notes, now, now),
            )
            new_app_id = int(cursor.lastrowid)
            conn.execute(
                """
                UPDATE copilot_notifications
                SET status = 'applied', application_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_app_id, now, notification_id),
            )
            updated_row = conn.execute(
                """
                SELECT id, opportunity_id, company, role, match_score,
                       matched_skills_json, missing_skills_json, tailored_resume_md,
                       message, status, is_priority_company, application_id, created_at, updated_at
                FROM copilot_notifications
                WHERE id = ?
                """,
                (notification_id,),
            ).fetchone()
            app_row = conn.execute(
                "SELECT id, company, role, status, match_score, notes, created_at, updated_at FROM applications WHERE id = ?",
                (new_app_id,),
            ).fetchone()
            return CopilotNotificationActionResponse(
                notification=_row_to_notification(updated_row),
                already_processed=False,
                application=ApplicationResponse(
                    id=int(app_row["id"]),
                    company=app_row["company"],
                    role=app_row["role"],
                    status=app_row["status"],
                    match_score=float(app_row["match_score"])
                    if app_row["match_score"] is not None
                    else None,
                    notes=app_row["notes"],
                    created_at=app_row["created_at"],
                    updated_at=app_row["updated_at"],
                ),
            )

        # Dismiss path
        if current_status == "dismissed":
            return CopilotNotificationActionResponse(
                notification=_row_to_notification(row),
                already_processed=True,
                application=None,
            )
        if current_status == "applied":
            raise ValueError("Cannot dismiss an already applied notification.")

        now = _utc_now_iso()
        conn.execute(
            "UPDATE copilot_notifications SET status = 'dismissed', updated_at = ? WHERE id = ?",
            (now, notification_id),
        )
        updated_row = conn.execute(
            """
            SELECT id, opportunity_id, company, role, match_score,
                   matched_skills_json, missing_skills_json, tailored_resume_md,
                   message, status, is_priority_company, application_id, created_at, updated_at
            FROM copilot_notifications
            WHERE id = ?
            """,
            (notification_id,),
        ).fetchone()
        return CopilotNotificationActionResponse(
            notification=_row_to_notification(updated_row),
            already_processed=False,
            application=None,
        )


def _lookup_company_context(company: str, role: str) -> tuple[str, str, str, str]:
    """Find matching demo opportunity metadata or synthesize clean fallback details."""
    c_low = company.strip().lower()
    r_low = role.strip().lower()
    for job in DEMO_OPPORTUNITIES:
        if job.company.lower() == c_low or (
            c_low.replace(" (simulated drop)", "") in job.company.lower()
            and job.role.lower() == r_low
        ):
            overview = (
                job.company_overview
                or f"{job.company} hires {job.experience_level} talent for {job.role} ({job.location}). {job.description}"
            )
            focus = (
                job.hiring_focus
                or f"Evaluates hands-on skill depth in {', '.join(job.requirements[:4])}, problem-solving clarity, and testing discipline."
            )
            return overview, focus, job.location, job.experience_level

    overview = f"{company} — {role} opening focused on practical delivery, clean engineering, and measurable impact."
    focus = f"Interviewers at {company} typically probe core technical fundamentals, real project trade-offs, and structured communication."
    return overview, focus, "Global / Remote", "All Levels"


def get_application_detail(
    app_id: int,
    db_path: Path | None = None,
    user_id: int = 1,
) -> ApplicationDetailResponse | None:
    """Fetch tracked application enriched with company info, tailored resume, and skill gaps."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        app_row = conn.execute(
            """
            SELECT id, company, role, status, match_score, notes, created_at, updated_at
            FROM applications
            WHERE id = ? AND user_id = ?
            """,
            (app_id, user_id),
        ).fetchone()
        if app_row is None:
            return None

        notif_row = conn.execute(
            """
            SELECT matched_skills_json, missing_skills_json, tailored_resume_md
            FROM copilot_notifications
            WHERE user_id = ?
              AND (
                  application_id = ?
                  OR (LOWER(company) = LOWER(?) AND LOWER(role) = LOWER(?))
              )
            ORDER BY id DESC
            LIMIT 1
            """,
            (user_id, app_id, app_row["company"], app_row["role"]),
        ).fetchone()

    app_obj = ApplicationResponse(
        id=int(app_row["id"]),
        company=app_row["company"],
        role=app_row["role"],
        status=app_row["status"],
        match_score=float(app_row["match_score"]) if app_row["match_score"] is not None else None,
        notes=app_row["notes"],
        created_at=app_row["created_at"],
        updated_at=app_row["updated_at"],
    )

    overview, focus, location, exp_level = _lookup_company_context(
        app_obj.company, app_obj.role
    )
    matched: list[str] = []
    missing: list[str] = []
    tailored_md: str | None = None

    if notif_row is not None:
        matched = json.loads(notif_row["matched_skills_json"])
        missing = json.loads(notif_row["missing_skills_json"])
        tailored_md = notif_row["tailored_resume_md"]
    else:
        profile = get_qualification_profile(db_path=db_path, user_id=user_id)
        for job in DEMO_OPPORTUNITIES:
            if job.company.lower() == app_obj.company.lower():
                if profile:
                    m = compute_match(profile.recognized_skills, job.requirements, job.weights)
                    matched = m.matched_skills
                    missing = m.missing_skills
                else:
                    missing = list(job.requirements)
                break

    return ApplicationDetailResponse(
        application=app_obj,
        company_overview=overview,
        hiring_focus=focus,
        location=location,
        experience_level=exp_level,
        matched_skills=matched,
        missing_skills=missing,
        tailored_resume_md=tailored_md,
    )


_SKILL_QUESTION_BANK: dict[str, tuple[str, list[str]]] = {
    "python": (
        "How do you structure clean, testable Python modules and handle edge cases like empty or invalid inputs?",
        ["Input validation & early returns", "Type hints & pure helper functions", "Unit tests with pytest"],
    ),
    "sql": (
        "Explain the difference between INNER JOIN, LEFT JOIN, and GROUP BY with HAVING using a real query example.",
        ["Preserving unmatched rows with LEFT JOIN", "Filtering groups with HAVING vs WHERE", "Indexing filter/join columns"],
    ),
    "docker": (
        "Walk through how you containerize an API with a Dockerfile and avoid bloating image size or leaking secrets.",
        ["Multi-stage or slim base image", ".dockerignore and non-root user", "Runtime env vars instead of baking .env"],
    ),
    "aws": (
        "How would you deploy a backend API and database safely on AWS with least-privilege permissions?",
        ["IAM least privilege roles", "Managed DB / storage separation", "Health checks & CloudWatch logs"],
    ),
    "react": (
        "How do you manage loading, error, and empty UI states cleanly in React without duplicating business logic?",
        ["Single state machine or explicit status flags", "Accessible aria-live alerts", "Server as source of truth for calculations"],
    ),
    "machine_learning": (
        "Why do we split development and held-out evaluation sets before tuning rules or model thresholds?",
        ["Preventing data leakage", "Measuring generalization on unseen cases", "Micro precision, recall, and harmonic F1"],
    ),
    "llm": (
        "How do you keep an LLM integration reliable and safe when external APIs time out or return invalid JSON?",
        ["Strict schema validation", "Bounded deadlines & non-retryable auth guards", "Deterministic offline fallback + human approval"],
    ),
    "fastapi": (
        "How does FastAPI use Pydantic schemas and dependency/lifespan hooks to validate contracts cleanly?",
        ["Automatic 422 validation", "Typed response models", "Clean separation from pure service math"],
    ),
}


class _GeminiInterviewPayload(BaseModel):
    technical_questions: list[TechnicalQuestionItem] = Field(..., min_length=1)
    knowledge_boosters: list[KnowledgeBoosterItem] = Field(..., min_length=1)
    communication_tips: list[CommunicationTipItem] = Field(..., min_length=1)
    confidence_checklist: list[str] = Field(..., min_length=1)


def _build_offline_interview_prep(req: InterviewPrepRequest, reason: str) -> InterviewPrepResponse:
    focus_skills = list(dict.fromkeys([*req.matched_skills, *req.missing_skills]))[:5]
    if not focus_skills:
        focus_skills = ["python", "sql", "fastapi"]

    questions: list[TechnicalQuestionItem] = []
    boosters: list[KnowledgeBoosterItem] = []

    for skill in focus_skills:
        is_gap = skill in req.missing_skills
        bank_q, points = _SKILL_QUESTION_BANK.get(
            skill,
            (
                f"Walk through a real problem you solved or studied involving {skill} for {req.role}.",
                [
                    f"Core fundamentals of {skill}",
                    "Trade-offs and failure handling",
                    "How you verified correctness",
                ],
            ),
        )
        questions.append(
            TechnicalQuestionItem(
                topic=skill,
                question=bank_q,
                why_asked=(
                    f"Gap check for {req.company}: {skill} is a required skill you are currently building."
                    if is_gap
                    else f"Strength verification for {req.company}: {skill} is a core matched skill."
                ),
                key_points=points,
            )
        )
        boosters.append(
            KnowledgeBoosterItem(
                concept=f"{skill.upper()} Readiness",
                summary=(
                    f"Focus on explaining how {skill} fits into end-to-end {req.role} workflows at {req.company}."
                ),
                quick_example=f"Prepare one 60-second walkthrough connecting {skill} to a measurable outcome.",
            )
        )

    project_ref = (
        req.projects_summary
        if req.projects_summary
        else f"your recent academic project aligned with {req.role}"
    )

    communication_tips = [
        CommunicationTipItem(
            title="Use STAR for Technical Stories",
            tip="Structure every project answer as Situation -> Task -> Action -> Measurable Result in under 90 seconds.",
            sample_phrase=f"In {project_ref}, my goal was to make the workflow reliable; I implemented validation and tests, cutting failures noticeably.",
        ),
        CommunicationTipItem(
            title="Turn Skill Gaps into Confidence",
            tip="Never bluff on a missing skill. State clearly what you know, bridge from a related skill, and show your active learning plan.",
            sample_phrase=f"I haven't used {req.missing_skills[0] if req.missing_skills else 'that tool'} in production yet, but I have hands-on experience in {req.matched_skills[0] if req.matched_skills else 'core fundamentals'} and built a practice module to bridge the gap.",
        ),
        CommunicationTipItem(
            title="Think Out Loud & Pause",
            tip="Clarify constraints for 15 seconds before answering. Slow, structured pacing projects confidence and prevents rushing.",
            sample_phrase="Before I jump into the implementation, let me confirm the expected inputs, edge cases, and failure handling.",
        ),
    ]

    checklist = [
        f"Review 2 core projects and map each to {req.company}'s {req.role} requirements.",
        f"Practice answering gap questions honestly for: {', '.join(req.missing_skills) or 'stretch topics'}.",
        "Speak slowly, pause after each sentence, and end technical answers with how you tested/verified them.",
    ]

    overview, focus, _loc, _exp = _lookup_company_context(req.company, req.role)
    return InterviewPrepResponse(
        company=req.company,
        role=req.role,
        company_overview=overview,
        hiring_focus=focus,
        mode="offline_fallback",
        model=None,
        technical_questions=questions,
        knowledge_boosters=boosters,
        communication_tips=communication_tips,
        confidence_checklist=checklist,
        disclaimer=(
            f"Offline deterministic interview coach ({reason}). "
            "Questions and tips are tailored to your verified and missing skills."
        ),
    )


def generate_interview_prep(
    req: InterviewPrepRequest,
    settings: Settings | None = None,
    client_factory: Callable[[str, int], Any] | None = None,
) -> InterviewPrepResponse:
    """Generate company-specific technical prep, knowledge boosters, and communication coaching."""
    cfg = settings or get_settings()
    overview, focus, _loc, _exp = _lookup_company_context(req.company, req.role)
    prompt = (
        f"Prepare interview coaching for a candidate interviewing for {req.role} at {req.company}.\n"
        f"Company overview: {overview}\n"
        f"Matched skills: {', '.join(req.matched_skills) or 'none'}\n"
        f"Missing skills to bridge honestly: {', '.join(req.missing_skills) or 'none'}\n"
        f"Project context: {req.projects_summary or 'candidate portfolio'}\n"
        "Return JSON with technical_questions (topic, question, why_asked, key_points), "
        "knowledge_boosters (concept, summary, quick_example), communication_tips (title, tip, sample_phrase), "
        "and confidence_checklist."
    )

    parsed, _used_calls, failure_reason = call_structured_interaction(
        prompt=prompt,
        system_instruction=(
            "You are an encouraging technical interview coach on X Hiring. "
            "Ground questions in the candidate's matched and missing skills."
        ),
        schema_cls=_GeminiInterviewPayload,
        settings=cfg,
        client_factory=client_factory,
    )
    if parsed is not None:
        return InterviewPrepResponse(
            company=req.company,
            role=req.role,
            company_overview=overview,
            hiring_focus=focus,
            mode="gemini",
            model=cfg.gemini_model,
            technical_questions=parsed.technical_questions,
            knowledge_boosters=parsed.knowledge_boosters,
            communication_tips=parsed.communication_tips,
            confidence_checklist=parsed.confidence_checklist,
            disclaimer="Generated by Gemini from structured role & skill context.",
        )

    return _build_offline_interview_prep(req, failure_reason or "AI request failed")
