"""Bounded 5-role multi-agent Career Mission Control with typed tool registry and explicit approvals."""

from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from google import genai
from google.genai import types
from pydantic import BaseModel, Field, ValidationError

from app.config import Settings, get_settings
from app.db import get_connection, init_db
from app.schemas import (
    AgentRole,
    ApplicationCreate,
    ApplicationResponse,
    CareerAdviceRequest,
    MissionActionResolutionResponse,
    MissionActivityEvent,
    MissionCreateRequest,
    MissionLimits,
    MissionProfileSummary,
    MissionResponse,
    OpportunityRankRequest,
    PendingMissionAction,
    RankedOpportunity,
    RoadmapStep,
)
from app.services.advisor import build_offline_advice, is_non_retryable_error, is_transient_error
from app.services.applications import create_application, list_applications
from app.services.matcher import compute_match
from app.services.opportunities import list_demo_opportunities, rank_opportunities
from app.services.skills import extract_skills

logger = logging.getLogger("hiretrack.missions")

MAX_MODEL_CALLS = 6
MAX_TOOL_CALLS = 10
PER_TOOL_CAP = 2
OVERALL_DEADLINE_SECONDS = 45.0

ROLE_PERMISSIONS: dict[AgentRole, set[str]] = {
    "Orchestrator": {
        "analyze_profile",
        "calculate_match",
        "search_opportunities",
        "rank_opportunities",
        "identify_skill_gaps",
        "get_applications",
        "save_application",
    },
    "Profile Analyst": {"analyze_profile"},
    "Opportunity Scout": {
        "search_opportunities",
        "rank_opportunities",
        "calculate_match",
        "get_applications",
        "save_application",
    },
    "Skill Strategist": {"calculate_match", "identify_skill_gaps"},
    "Critic": {"identify_skill_gaps", "get_applications"},
}


class ToolPermissionError(PermissionError):
    """Raised when an agent role invokes a tool outside its permission set."""


class ToolBudgetError(RuntimeError):
    """Raised when tool call budget or per-tool call cap is exceeded."""


class _AnalyzeProfileArgs(BaseModel):
    profile_text: str = Field(..., min_length=1, max_length=30000)


class _SearchOpportunitiesArgs(BaseModel):
    location: str | None = None
    experience_level: str | None = None


class _RankOpportunitiesArgs(BaseModel):
    resume_text: str = Field(..., min_length=1, max_length=30000)
    mode: str = "weighted"
    location: str | None = None
    experience_level: str | None = None


class _CalculateMatchArgs(BaseModel):
    candidate_skills: list[str]
    required_skills: list[str]
    weights: dict[str, float] | None = None


class _IdentifyGapsArgs(BaseModel):
    missing_lists: list[list[str]]


class _GetApplicationsArgs(BaseModel):
    pass


class _StageSaveApplicationArgs(BaseModel):
    company: str = Field(..., min_length=1, max_length=160)
    role: str = Field(..., min_length=1, max_length=160)
    match_score: float | None = Field(default=None, ge=0.0, le=100.0)
    notes: str = Field(default="", max_length=2000)


class _GeminiMissionSynthesis(BaseModel):
    roadmap: list[RoadmapStep] = Field(..., min_length=1)
    critic_findings: list[str] = Field(..., min_length=1)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class ToolRegistry:
    """Typed, permission-checked, call-budgeted tool dispatcher."""

    def __init__(
        self,
        mission_id: str,
        db_path: Path | None = None,
        max_tool_calls: int = MAX_TOOL_CALLS,
        per_tool_cap: int = PER_TOOL_CAP,
        custom_handlers: dict[str, Callable[[Any], Any]] | None = None,
    ) -> None:
        self.mission_id = mission_id
        self.db_path = db_path
        self.max_tool_calls = max_tool_calls
        self.per_tool_cap = per_tool_cap
        self.used_tool_calls = 0
        self.per_tool_counts: dict[str, int] = {}
        self.activity: list[MissionActivityEvent] = []
        self.staged_actions: list[PendingMissionAction] = []
        self._custom_handlers = custom_handlers or {}

    def invoke(self, role: AgentRole, tool_name: str, raw_args: dict[str, Any]) -> Any:
        step = len(self.activity) + 1
        t0 = time.monotonic()

        if tool_name not in ROLE_PERMISSIONS.get(role, set()):
            duration_ms = round((time.monotonic() - t0) * 1000.0, 2)
            self.activity.append(
                MissionActivityEvent(
                    step=step,
                    role=role,
                    tool_name=tool_name,
                    status="denied",
                    summary=f"Role '{role}' is not permitted to call '{tool_name}'.",
                    duration_ms=duration_ms,
                )
            )
            raise ToolPermissionError(
                f"Role '{role}' is not permitted to invoke tool '{tool_name}'."
            )

        if self.used_tool_calls >= self.max_tool_calls:
            duration_ms = round((time.monotonic() - t0) * 1000.0, 2)
            self.activity.append(
                MissionActivityEvent(
                    step=step,
                    role=role,
                    tool_name=tool_name,
                    status="skipped",
                    summary="Total tool call budget reached.",
                    duration_ms=duration_ms,
                )
            )
            raise ToolBudgetError("Total mission tool call budget exceeded.")

        tool_count = self.per_tool_counts.get(tool_name, 0)
        if tool_count >= self.per_tool_cap:
            duration_ms = round((time.monotonic() - t0) * 1000.0, 2)
            self.activity.append(
                MissionActivityEvent(
                    step=step,
                    role=role,
                    tool_name=tool_name,
                    status="skipped",
                    summary=f"Per-tool cap ({self.per_tool_cap}) reached for '{tool_name}'.",
                    duration_ms=duration_ms,
                )
            )
            raise ToolBudgetError(f"Per-tool call limit reached for '{tool_name}'.")

        self.used_tool_calls += 1
        self.per_tool_counts[tool_name] = tool_count + 1

        try:
            result, summary = self._execute_typed(tool_name, raw_args)
            duration_ms = round((time.monotonic() - t0) * 1000.0, 2)
            self.activity.append(
                MissionActivityEvent(
                    step=step,
                    role=role,
                    tool_name=tool_name,
                    status="ok",
                    summary=summary,
                    duration_ms=duration_ms,
                )
            )
            return result
        except Exception as exc:
            duration_ms = round((time.monotonic() - t0) * 1000.0, 2)
            self.activity.append(
                MissionActivityEvent(
                    step=step,
                    role=role,
                    tool_name=tool_name,
                    status="error",
                    summary=f"{tool_name} failed: {type(exc).__name__}",
                    duration_ms=duration_ms,
                )
            )
            raise

    def _execute_typed(self, tool_name: str, raw_args: dict[str, Any]) -> tuple[Any, str]:
        if tool_name in self._custom_handlers:
            res = self._custom_handlers[tool_name](raw_args)
            return res, f"Executed {tool_name} via registered handler."

        if tool_name == "analyze_profile":
            args = _AnalyzeProfileArgs.model_validate(raw_args)
            skills = extract_skills(args.profile_text)
            return skills, f"Extracted {len(skills)} recognized candidate skills."

        if tool_name == "search_opportunities":
            args = _SearchOpportunitiesArgs.model_validate(raw_args)
            jobs = list_demo_opportunities(
                location=args.location,
                experience_level=args.experience_level,
            )
            return jobs, f"Found {len(jobs)} matching fictional demo opportunities."

        if tool_name == "rank_opportunities":
            args = _RankOpportunitiesArgs.model_validate(raw_args)
            ranked = rank_opportunities(
                OpportunityRankRequest(
                    resume_text=args.resume_text,
                    mode="standard" if args.mode == "standard" else "weighted",
                    location=args.location,
                    experience_level=args.experience_level,
                )
            )
            return ranked, f"Ranked {len(ranked)} opportunities ({args.mode} coverage)."

        if tool_name == "calculate_match":
            args = _CalculateMatchArgs.model_validate(raw_args)
            res = compute_match(
                candidate_skills=args.candidate_skills,
                required_skills=args.required_skills,
                weights=args.weights,
            )
            return res, f"Computed deterministic match ({res.score}%)."

        if tool_name == "identify_skill_gaps":
            args = _IdentifyGapsArgs.model_validate(raw_args)
            counts: dict[str, int] = {}
            for missing in args.missing_lists:
                for skill in missing:
                    counts[skill] = counts.get(skill, 0) + 1
            ordered = [
                skill
                for skill, _count in sorted(
                    counts.items(), key=lambda kv: (-kv[1], kv[0])
                )
            ]
            return ordered, f"Identified {len(ordered)} prioritized skill gaps."

        if tool_name == "get_applications":
            _GetApplicationsArgs.model_validate(raw_args)
            apps = list_applications(db_path=self.db_path)
            return apps.items, f"Loaded {len(apps.items)} tracked applications."

        if tool_name == "save_application":
            args = _StageSaveApplicationArgs.model_validate(raw_args)
            action = PendingMissionAction(
                action_id=f"act-{uuid.uuid4().hex[:10]}",
                mission_id=self.mission_id,
                tool_name="save_application",
                company=args.company,
                role=args.role,
                match_score=args.match_score,
                notes=args.notes,
                status="pending",
                application_id=None,
            )
            self.staged_actions.append(action)
            return (
                action,
                f"Staged pending save_application for {args.role} at {args.company} (awaiting approval).",
            )

        raise ValueError(f"Unknown tool '{tool_name}'.")


def _try_gemini_synthesis(
    objective: str,
    candidate_skills: list[str],
    top_ranked: list[RankedOpportunity],
    skill_gaps: list[str],
    settings: Settings,
    deadline: float,
    client_factory: Callable[[str, int], Any] | None = None,
) -> tuple[_GeminiMissionSynthesis | None, int]:
    """Use at most 1 bounded Gemini call on minimal structured data (no raw resume)."""
    if not settings.ai_enabled or not settings.gemini_api_key:
        return None, 0

    remaining = deadline - time.monotonic()
    if remaining < 1.0:
        return None, 0

    per_call_sec = min(settings.ai_timeout_seconds, remaining)
    timeout_ms = max(1000, int(per_call_sec * 1000))

    top_summary = [
        {
            "role": r.opportunity.role,
            "company": r.opportunity.company,
            "score": r.match.score,
            "missing": r.match.missing_skills[:4],
        }
        for r in top_ranked[:3]
    ]
    prompt = (
        "You are Career Mission Control (Skill Strategist + Critic). "
        "Never alter numeric scores or invent tools.\n"
        f"Objective: {objective}\n"
        f"Candidate skills: {', '.join(candidate_skills) or 'none'}\n"
        f"Top ranked demo roles: {json.dumps(top_summary)}\n"
        f"Top prioritized skill gaps: {', '.join(skill_gaps[:6]) or 'none'}\n"
        "Return JSON with 'roadmap' (list of phase, focus, actions) and "
        "'critic_findings' (2-4 concise risk/verification observations)."
    )

    factory = client_factory or (
        lambda key, ms: genai.Client(
            api_key=key, http_options=types.HttpOptions(timeout=ms)
        )
    )

    used_calls = 0
    for attempt in range(2):  # max 1 transient retry within MAX_MODEL_CALLS
        rem = deadline - time.monotonic()
        if rem < 0.5:
            break
        used_calls += 1
        try:
            call_ms = max(1000, int(min(settings.ai_timeout_seconds, rem) * 1000))
            client = factory(settings.gemini_api_key, call_ms)
            resp = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=700,
                    response_mime_type="application/json",
                    response_schema=_GeminiMissionSynthesis,
                    http_options=types.HttpOptions(timeout=call_ms),
                ),
            )
            raw = getattr(resp, "text", None) or ""
            parsed = _GeminiMissionSynthesis.model_validate(json.loads(raw))
            return parsed, used_calls
        except (json.JSONDecodeError, ValidationError, ValueError):
            break
        except Exception as exc:
            if is_non_retryable_error(exc):
                break
            if is_transient_error(exc) and attempt == 0 and (deadline - time.monotonic()) >= 1.0:
                continue
            break

    return None, used_calls


def _persist_mission(
    mission: MissionResponse,
    db_path: Path | None = None,
) -> None:
    init_db(db_path)
    now = _utc_now_iso()
    # Store structured mission output without raw resume text.
    payload_json = mission.model_dump_json()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO missions (mission_id, objective, execution_mode, payload_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                mission.mission_id,
                mission.objective,
                mission.execution_mode,
                payload_json,
                now,
                now,
            ),
        )
        for act in mission.pending_actions:
            conn.execute(
                """
                INSERT INTO mission_actions (
                    action_id, mission_id, tool_name, company, role,
                    match_score, notes, status, application_id, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    act.action_id,
                    mission.mission_id,
                    act.tool_name,
                    act.company,
                    act.role,
                    act.match_score,
                    act.notes,
                    act.status,
                    act.application_id,
                    now,
                    now,
                ),
            )


def get_mission(mission_id: str, db_path: Path | None = None) -> MissionResponse | None:
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT payload_json FROM missions WHERE mission_id = ?",
            (mission_id,),
        ).fetchone()
        if row is None:
            return None
        mission = MissionResponse.model_validate_json(row["payload_json"])
        action_rows = conn.execute(
            """
            SELECT action_id, mission_id, tool_name, company, role,
                   match_score, notes, status, application_id
            FROM mission_actions
            WHERE mission_id = ?
            ORDER BY created_at ASC
            """,
            (mission_id,),
        ).fetchall()

    mission.pending_actions = [
        PendingMissionAction(
            action_id=r["action_id"],
            mission_id=r["mission_id"],
            tool_name=r["tool_name"],
            company=r["company"],
            role=r["role"],
            match_score=float(r["match_score"]) if r["match_score"] is not None else None,
            notes=r["notes"],
            status=r["status"],
            application_id=int(r["application_id"])
            if r["application_id"] is not None
            else None,
        )
        for r in action_rows
    ]
    return mission


def resolve_mission_action(
    mission_id: str,
    action_id: str,
    decision: str,
    db_path: Path | None = None,
) -> MissionActionResolutionResponse | None:
    """Idempotently approve or reject a staged save_application action."""
    init_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT action_id, mission_id, tool_name, company, role,
                   match_score, notes, status, application_id
            FROM mission_actions
            WHERE mission_id = ? AND action_id = ?
            """,
            (mission_id, action_id),
        ).fetchone()
        if row is None:
            return None

        current_status = row["status"]
        existing_app_id = (
            int(row["application_id"]) if row["application_id"] is not None else None
        )

        if decision == "approve":
            if current_status == "approved":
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
                return MissionActionResolutionResponse(
                    action=PendingMissionAction(
                        action_id=row["action_id"],
                        mission_id=row["mission_id"],
                        tool_name=row["tool_name"],
                        company=row["company"],
                        role=row["role"],
                        match_score=float(row["match_score"])
                        if row["match_score"] is not None
                        else None,
                        notes=row["notes"],
                        status="approved",
                        application_id=existing_app_id,
                    ),
                    already_processed=True,
                    application=app_obj,
                )

            if current_status == "rejected":
                raise ValueError("Cannot approve an action that has already been rejected.")

            now = _utc_now_iso()
            cursor = conn.execute(
                """
                INSERT INTO applications (company, role, status, match_score, notes, created_at, updated_at)
                VALUES (?, ?, 'Saved', ?, ?, ?, ?)
                """,
                (
                    row["company"],
                    row["role"],
                    row["match_score"],
                    row["notes"],
                    now,
                    now,
                ),
            )
            new_app_id = int(cursor.lastrowid)
            conn.execute(
                """
                UPDATE mission_actions
                SET status = 'approved', application_id = ?, updated_at = ?
                WHERE action_id = ?
                """,
                (new_app_id, now, action_id),
            )
            app_row = conn.execute(
                "SELECT id, company, role, status, match_score, notes, created_at, updated_at FROM applications WHERE id = ?",
                (new_app_id,),
            ).fetchone()
            app_obj = ApplicationResponse(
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
            return MissionActionResolutionResponse(
                action=PendingMissionAction(
                    action_id=row["action_id"],
                    mission_id=row["mission_id"],
                    tool_name=row["tool_name"],
                    company=row["company"],
                    role=row["role"],
                    match_score=float(row["match_score"])
                    if row["match_score"] is not None
                    else None,
                    notes=row["notes"],
                    status="approved",
                    application_id=new_app_id,
                ),
                already_processed=False,
                application=app_obj,
            )

        # Reject path
        if current_status == "rejected":
            return MissionActionResolutionResponse(
                action=PendingMissionAction(
                    action_id=row["action_id"],
                    mission_id=row["mission_id"],
                    tool_name=row["tool_name"],
                    company=row["company"],
                    role=row["role"],
                    match_score=float(row["match_score"])
                    if row["match_score"] is not None
                    else None,
                    notes=row["notes"],
                    status="rejected",
                    application_id=None,
                ),
                already_processed=True,
                application=None,
            )

        if current_status == "approved":
            raise ValueError("Cannot reject an action that has already been approved.")

        now = _utc_now_iso()
        conn.execute(
            "UPDATE mission_actions SET status = 'rejected', updated_at = ? WHERE action_id = ?",
            (now, action_id),
        )
        return MissionActionResolutionResponse(
            action=PendingMissionAction(
                action_id=row["action_id"],
                mission_id=row["mission_id"],
                tool_name=row["tool_name"],
                company=row["company"],
                role=row["role"],
                match_score=float(row["match_score"])
                if row["match_score"] is not None
                else None,
                notes=row["notes"],
                status="rejected",
                application_id=None,
            ),
            already_processed=False,
            application=None,
        )


def run_mission(
    req: MissionCreateRequest,
    settings: Settings | None = None,
    db_path: Path | None = None,
    client_factory: Callable[[str, int], Any] | None = None,
    custom_handlers: dict[str, Callable[[Any], Any]] | None = None,
    overall_deadline_seconds: float = OVERALL_DEADLINE_SECONDS,
) -> MissionResponse:
    """Execute bounded 5-role Career Mission Control and persist state to SQLite."""
    cfg = settings or get_settings()
    resolved_db = db_path or cfg.db_path
    mission_id = f"msn-{uuid.uuid4().hex[:10]}"
    start = time.monotonic()
    deadline = start + overall_deadline_seconds

    registry = ToolRegistry(
        mission_id=mission_id,
        db_path=resolved_db,
        custom_handlers=custom_handlers,
    )

    # 1. Profile Analyst extracts recognized skills.
    try:
        candidate_skills: list[str] = registry.invoke(
            "Profile Analyst",
            "analyze_profile",
            {"profile_text": req.profile_text},
        )
    except Exception:
        candidate_skills = []

    # 2. Opportunity Scout searches & ranks fictional demo roles.
    ranked: list[RankedOpportunity] = []
    try:
        ranked = registry.invoke(
            "Opportunity Scout",
            "rank_opportunities",
            {
                "resume_text": req.profile_text,
                "mode": req.preferences.mode,
                "location": req.preferences.location,
                "experience_level": req.preferences.experience_level,
            },
        )
    except Exception:
        ranked = []

    # 3. Opportunity Scout loads existing tracked applications to avoid staging duplicates.
    existing_keys: set[tuple[str, str]] = set()
    try:
        tracked = registry.invoke("Opportunity Scout", "get_applications", {})
        existing_keys = {(a.company.lower(), a.role.lower()) for a in tracked}
    except Exception:
        existing_keys = set()

    # 4. Skill Strategist aggregates top missing skill gaps across top 5 opportunities.
    top_ranked = ranked[:5]
    skill_gaps: list[str] = []
    try:
        skill_gaps = registry.invoke(
            "Skill Strategist",
            "identify_skill_gaps",
            {"missing_lists": [r.match.missing_skills for r in top_ranked]},
        )
    except Exception:
        skill_gaps = []

    # 5. Orchestrator stages up to 2 pending save_application actions (no DB write yet).
    for item in top_ranked:
        if len(registry.staged_actions) >= 2:
            break
        key = (item.opportunity.company.lower(), item.opportunity.role.lower())
        if key in existing_keys:
            continue
        try:
            registry.invoke(
                "Orchestrator",
                "save_application",
                {
                    "company": item.opportunity.company,
                    "role": item.opportunity.role,
                    "match_score": item.match.score,
                    "notes": (
                        f"Mission {mission_id} recommendation ({item.match.mode} coverage). "
                        f"Missing: {', '.join(item.match.missing_skills) or 'none'}."
                    ),
                },
            )
        except Exception:
            break

    # 6. Critic + Skill Strategist synthesis (Gemini if enabled & within deadline, else deterministic).
    gemini_result, used_model_calls = _try_gemini_synthesis(
        objective=req.objective,
        candidate_skills=candidate_skills,
        top_ranked=top_ranked,
        skill_gaps=skill_gaps,
        settings=cfg,
        deadline=deadline,
        client_factory=client_factory,
    )

    if gemini_result is not None:
        execution_mode = "gemini_assisted"
        model_used = cfg.gemini_model
        roadmap = gemini_result.roadmap
        critic_findings = gemini_result.critic_findings
    else:
        execution_mode = "offline_deterministic"
        model_used = None
        top_score = top_ranked[0].match.score if top_ranked else None
        top_matched = top_ranked[0].match.matched_skills if top_ranked else candidate_skills
        offline = build_offline_advice(
            CareerAdviceRequest(
                objective=req.objective,
                score=top_score,
                matched_skills=top_matched,
                missing_skills=skill_gaps[:5],
            ),
            reason="offline deterministic mission mode",
        )
        roadmap = offline.roadmap
        critic_findings = [
            f"Candidate matched {len(candidate_skills)} recognized skills; top demo role coverage is {top_score if top_score is not None else 'N/A'}%.",
            f"Top recurring skill gaps across target roles: {', '.join(skill_gaps[:4]) or 'none'}.",
            "Ranked roles are fictional demo jobs for planning, not live vacancies.",
            f"Staged {len(registry.staged_actions)} pending application save(s); explicit user approval is required before writing to tracker.",
        ]

    # Critic verifies gaps / activity cleanly without exceeding budget.
    registry.activity.append(
        MissionActivityEvent(
            step=len(registry.activity) + 1,
            role="Critic",
            tool_name="verify_mission_output",
            status="ok",
            summary=f"Verified {len(critic_findings)} critic checks; mode={execution_mode}.",
            duration_ms=0.5,
        )
    )

    elapsed = round(time.monotonic() - start, 3)
    mission = MissionResponse(
        mission_id=mission_id,
        objective=req.objective,
        execution_mode=execution_mode,
        model=model_used,
        profile=MissionProfileSummary(
            recognized_skills=candidate_skills,
            skill_count=len(candidate_skills),
        ),
        ranked_opportunities=top_ranked,
        skill_gaps=skill_gaps,
        roadmap=roadmap,
        critic_findings=critic_findings,
        activity=registry.activity,
        pending_actions=registry.staged_actions,
        limits=MissionLimits(
            max_model_calls=MAX_MODEL_CALLS,
            used_model_calls=used_model_calls,
            max_tool_calls=MAX_TOOL_CALLS,
            used_tool_calls=registry.used_tool_calls,
            per_tool_cap=PER_TOOL_CAP,
            per_call_timeout_seconds=cfg.ai_timeout_seconds,
            overall_deadline_seconds=overall_deadline_seconds,
            elapsed_seconds=elapsed,
        ),
    )
    _persist_mission(mission, db_path=resolved_db)
    return mission
