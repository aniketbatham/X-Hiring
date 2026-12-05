"""Tests for M7 Career Mission Control, permissions, budgets, and idempotent approvals."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.schemas import MissionCreateRequest
from app.services.missions import ToolBudgetError, ToolPermissionError, ToolRegistry, run_mission


def test_offline_mission_and_explicit_approval_idempotency(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(tmp_path / "missions.db"))
    monkeypatch.setenv("AI_ENABLED", "false")

    with TestClient(app) as client:
        resp = client.post(
            "/missions",
            json={
                "profile_text": "I know Python, SQL, basic machine learning and data visualization.",
                "objective": "I want to become an AI Engineer in six months.",
            },
        )
        assert resp.status_code == 200
        mission = resp.json()
        assert mission["execution_mode"] == "offline_deterministic"
        assert mission["model"] is None
        assert "python" in mission["profile"]["recognized_skills"]
        assert len(mission["ranked_opportunities"]) >= 1
        assert len(mission["pending_actions"]) == 2
        assert mission["limits"]["max_model_calls"] == 6
        assert mission["limits"]["max_tool_calls"] == 10
        assert mission["limits"]["used_model_calls"] == 0

        # Confirm zero applications were written prior to approval
        apps_before = client.get("/applications").json()["items"]
        assert len(apps_before) == 0

        action_one = mission["pending_actions"][0]
        action_two = mission["pending_actions"][1]

        # Approve first action
        app_resp = client.post(
            f"/missions/{mission['mission_id']}/actions/{action_one['action_id']}/approve"
        )
        assert app_resp.status_code == 200
        assert app_resp.json()["already_processed"] is False
        assert app_resp.json()["action"]["status"] == "approved"
        assert app_resp.json()["application"]["company"] == action_one["company"]

        # Repeat approval is idempotent and does not duplicate application
        repeat_resp = client.post(
            f"/missions/{mission['mission_id']}/actions/{action_one['action_id']}/approve"
        )
        assert repeat_resp.status_code == 200
        assert repeat_resp.json()["already_processed"] is True

        # Reject second action -> never writes to applications
        rej_resp = client.post(
            f"/missions/{mission['mission_id']}/actions/{action_two['action_id']}/reject"
        )
        assert rej_resp.status_code == 200
        assert rej_resp.json()["action"]["status"] == "rejected"

        apps_after = client.get("/applications").json()["items"]
        assert len(apps_after) == 1

        # Fetch persisted mission state
        get_resp = client.get(f"/missions/{mission['mission_id']}")
        assert get_resp.status_code == 200
        statuses = {a["action_id"]: a["status"] for a in get_resp.json()["pending_actions"]}
        assert statuses[action_one["action_id"]] == "approved"
        assert statuses[action_two["action_id"]] == "rejected"


def test_role_permissions_and_per_tool_cap(tmp_path: Path) -> None:
    registry = ToolRegistry(mission_id="msn-perm", db_path=tmp_path / "perm.db")

    # Critic cannot invoke save_application
    with pytest.raises(ToolPermissionError):
        registry.invoke(
            "Critic",
            "save_application",
            {"company": "Demo", "role": "SWE", "match_score": 50.0},
        )

    # Profile Analyst cannot invoke rank_opportunities
    with pytest.raises(ToolPermissionError):
        registry.invoke(
            "Profile Analyst",
            "rank_opportunities",
            {"resume_text": "Python"},
        )

    # Per-tool cap = 2
    registry.invoke("Profile Analyst", "analyze_profile", {"profile_text": "Python"})
    registry.invoke("Profile Analyst", "analyze_profile", {"profile_text": "SQL"})
    with pytest.raises(ToolBudgetError):
        registry.invoke("Profile Analyst", "analyze_profile", {"profile_text": "Docker"})


def test_mission_handles_failed_tool_and_timeout_and_mocked_gemini(tmp_path: Path) -> None:
    db_file = tmp_path / "gemini_mission.db"
    settings = Settings(
        service_name="hiretrack-ai",
        db_path=db_file,
        ai_enabled=True,
        gemini_model="gemini-3.5-flash-lite",
        ai_timeout_seconds=5.0,
        gemini_api_key="fake-key",
    )

    valid_json = json.dumps(
        {
            "roadmap": [
                {
                    "phase": "Months 1-2",
                    "focus": "LLM & Docker foundations",
                    "actions": ["Containerize a FastAPI app with Docker"],
                }
            ],
            "critic_findings": [
                "Scores are strictly deterministic from skill overlap.",
                "Pending saves require explicit user confirmation.",
            ],
        }
    )
    fake_client = SimpleNamespace(
        interactions=SimpleNamespace(
            create=lambda **_kw: SimpleNamespace(output_text=valid_json)
        )
    )

    res = run_mission(
        MissionCreateRequest(
            profile_text="Python, SQL, Machine Learning",
            objective="Become an AI Engineer",
        ),
        settings=settings,
        db_path=db_file,
        client_factory=lambda _k, _t: fake_client,
    )
    assert res.execution_mode == "gemini_assisted"
    assert res.limits.used_model_calls == 1

    # Failed tool + exceeded deadline gracefully falls back without raising
    def failing_tool(_args):
        raise RuntimeError("Simulated tool failure")

    fallback_res = run_mission(
        MissionCreateRequest(
            profile_text="Python, SQL",
            objective="AI Engineer",
        ),
        settings=settings,
        db_path=db_file,
        custom_handlers={"rank_opportunities": failing_tool},
        overall_deadline_seconds=0.01,
    )
    assert fallback_res.execution_mode == "offline_deterministic"
    assert any(ev.status == "error" for ev in fallback_res.activity)
