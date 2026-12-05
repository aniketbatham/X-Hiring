"""Tests for Smart Qualification Copilot, tailored resume drafts, notifications, and Interview Coach."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_copilot_profile_scan_tailor_notify_and_idempotent_apply(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(tmp_path / "copilot.db"))
    monkeypatch.setenv("AI_ENABLED", "false")

    with TestClient(app) as client:
        # Save qualification profile
        prof_resp = client.put(
            "/copilot/profile",
            json={
                "full_name": "Aniket Verma",
                "degree": "B.Tech Computer Science",
                "graduation_year": "2026",
                "skills_input": "Python, SQL, Excel, Machine Learning, FastAPI, Git",
                "projects_summary": "Built a student analytics dashboard in FastAPI and SQLite.",
                "target_roles": "Data Analyst, AI Engineer Intern",
                "preferred_location": "All",
                "min_match_score": 50.0,
            },
        )
        assert prof_resp.status_code == 200
        assert "python" in prof_resp.json()["recognized_skills"]

        # Run scan including a simulated newly arrived opportunity
        scan_resp = client.post(
            "/copilot/scan",
            json={
                "simulated_opportunity": {
                    "company": "Zenith AI",
                    "role": "Junior AI Developer",
                    "location": "Remote",
                    "experience_level": "Intern",
                    "description": "Required: Python, SQL, FastAPI, Docker.",
                }
            },
        )
        assert scan_resp.status_code == 200
        scan_data = scan_resp.json()
        assert scan_data["new_notifications"] >= 1
        assert scan_data["unread_count"] == scan_data["new_notifications"]

        sim_notif = next(
            n for n in scan_data["notifications"] if "Zenith AI" in n["company"]
        )
        assert sim_notif["match_score"] == 75.0
        assert "Tailored Resume Draft" in sim_notif["tailored_resume_md"]
        assert "Aniket Verma" in sim_notif["tailored_resume_md"]
        assert sim_notif["status"] == "unread_pending"

        # Approve & Apply writes once to tracker with status='Applied'
        apply_resp = client.post(f"/copilot/notifications/{sim_notif['id']}/apply")
        assert apply_resp.status_code == 200
        assert apply_resp.json()["already_processed"] is False
        assert apply_resp.json()["application"]["status"] == "Applied"

        # Repeating apply is idempotent
        repeat_resp = client.post(f"/copilot/notifications/{sim_notif['id']}/apply")
        assert repeat_resp.status_code == 200
        assert repeat_resp.json()["already_processed"] is True

        # Tracker contains 1 Applied record
        apps = client.get("/applications").json()["items"]
        assert len(apps) == 1
        assert apps[0]["status"] == "Applied"


def test_interview_prep_offline_covers_technical_knowledge_and_confidence(
    monkeypatch,
) -> None:
    monkeypatch.setenv("AI_ENABLED", "false")
    with TestClient(app) as client:
        resp = client.post(
            "/interview-prep",
            json={
                "company": "VectorForge AI",
                "role": "AI Engineer Intern",
                "matched_skills": ["python", "sql"],
                "missing_skills": ["docker", "llm"],
                "projects_summary": "FastAPI Skill Matcher",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "offline_fallback"
        assert len(data["technical_questions"]) >= 4
        assert len(data["knowledge_boosters"]) >= 4
        assert len(data["communication_tips"]) >= 3
        assert len(data["confidence_checklist"]) >= 3


def test_interview_prep_gemini_interactions_mocked() -> None:
    import json
    from types import SimpleNamespace
    from app.config import Settings
    from app.schemas import InterviewPrepRequest
    from app.services.copilot import generate_interview_prep

    payload = {
        "technical_questions": [
            {
                "topic": "Docker",
                "question": "How would you containerize a FastAPI service?",
                "why_asked": "Checks practical deployment basics.",
                "key_points": ["Multi-stage build", "Non-root user"],
            }
        ],
        "knowledge_boosters": [
            {
                "concept": "Container layers",
                "summary": "Order Dockerfile instructions by change frequency.",
                "quick_example": "COPY requirements.txt before COPY .",
            }
        ],
        "communication_tips": [
            {
                "title": "Bridge missing skills honestly",
                "tip": "Connect adjacent Python experience to new tooling.",
                "sample_phrase": "I haven't shipped Docker in production yet, so I built a local Compose setup this week.",
            }
        ],
        "confidence_checklist": ["Review two concrete Python/SQL metrics"],
    }
    fake_client = SimpleNamespace(
        interactions=SimpleNamespace(
            create=lambda **_kw: SimpleNamespace(output_text=json.dumps(payload))
        )
    )
    cfg = Settings(
        service_name="hiretrack-ai",
        db_path=Path("data/test.db"),
        ai_enabled=True,
        gemini_model="gemini-3.5-flash-lite",
        ai_timeout_seconds=10.0,
        gemini_api_key="fake-key",
    )
    res = generate_interview_prep(
        InterviewPrepRequest(
            company="VectorForge AI",
            role="AI Engineer Intern",
            matched_skills=["python", "sql"],
            missing_skills=["docker"],
        ),
        settings=cfg,
        client_factory=lambda _k, _t: fake_client,
    )
    assert res.mode == "gemini"
    assert res.model == "gemini-3.5-flash-lite"
    assert res.technical_questions[0].topic == "Docker"


def test_full_autopilot_auto_tailors_and_auto_applies_on_new_opportunity(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(tmp_path / "autopilot.db"))
    monkeypatch.setenv("AI_ENABLED", "false")

    with TestClient(app) as client:
        prof = client.put(
            "/copilot/profile",
            json={
                "full_name": "Riya Singh",
                "degree": "B.Tech CS",
                "graduation_year": "2026",
                "skills_input": "Python, SQL, FastAPI, Docker, Git",
                "projects_summary": "Built automated resume pipeline.",
                "target_roles": "Backend Intern",
                "preferred_location": "All",
                "min_match_score": 70.0,
                "automation_mode": "full_autopilot",
            },
        )
        assert prof.status_code == 200
        assert prof.json()["automation_mode"] == "full_autopilot"

        scan = client.post(
            "/copilot/scan",
            json={
                "simulated_opportunity": {
                    "company": "AutoScale Tech",
                    "role": "FastAPI Backend Intern",
                    "location": "Remote",
                    "experience_level": "Intern",
                    "description": "Python, SQL, FastAPI, Docker",
                }
            },
        )
        assert scan.status_code == 200
        scan_data = scan.json()
        assert scan_data["auto_applied_count"] >= 1
        assert scan_data["unread_count"] == 0

        applied_apps = client.get("/applications").json()["items"]
        assert len(applied_apps) == scan_data["auto_applied_count"]
        assert all(app_item["status"] == "Applied" for app_item in applied_apps)
        assert any("AutoScale Tech" in app_item["company"] for app_item in applied_apps)

        # Clicking a company in Application Tracker fetches full company details + tailored resume
        first_id = applied_apps[0]["id"]
        detail_resp = client.get(f"/applications/{first_id}/detail")
        assert detail_resp.status_code == 200
        detail = detail_resp.json()
        assert detail["application"]["id"] == first_id
        assert detail["company_overview"]
        assert detail["hiring_focus"]
        assert detail["tailored_resume_md"] is not None


def test_copilot_respects_experience_level_and_priority_companies(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(tmp_path / "filters.db"))
    monkeypatch.setenv("AI_ENABLED", "false")

    with TestClient(app) as client:
        client.put(
            "/copilot/profile",
            json={
                "full_name": "Karan Patel",
                "degree": "Software Engineer",
                "graduation_year": "2024",
                "skills_input": "Python, SQL, FastAPI, Docker, Machine Learning",
                "projects_summary": "API microservices",
                "target_roles": "Backend Engineer",
                "preferred_location": "All",
                "preferred_experience_level": "Intern",
                "priority_companies": "VectorForge",
                "min_match_score": 50.0,
                "automation_mode": "full_autopilot",
            },
        ).raise_for_status()

        scan = client.post("/copilot/scan", json={}).json()
        assert scan["auto_applied_count"] >= 1
        # Priority company should be placed first and marked is_priority_company=True
        first = scan["notifications"][0]
        assert "VectorForge" in first["company"]
        assert first["is_priority_company"] is True
        assert "[Priority Company]" in first["message"]


def test_updating_to_priority_and_full_autopilot_upgrades_pending_notifications(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(tmp_path / "upgrade.db"))
    monkeypatch.setenv("AI_ENABLED", "false")

    with TestClient(app) as client:
        # First scan in review_first mode creates unread_pending without priority tag
        client.put(
            "/copilot/profile",
            json={
                "full_name": "Meera",
                "degree": "B.Tech",
                "graduation_year": "2025",
                "skills_input": "Python, SQL, Machine Learning",
                "min_match_score": 50.0,
                "automation_mode": "review_first",
            },
        ).raise_for_status()
        first_scan = client.post("/copilot/scan", json={}).json()
        assert first_scan["unread_count"] >= 1
        assert first_scan["auto_applied_count"] == 0

        # Upgrade to full_autopilot + priority_companies="VectorForge"
        client.put(
            "/copilot/profile",
            json={
                "full_name": "Meera",
                "degree": "B.Tech",
                "graduation_year": "2025",
                "skills_input": "Python, SQL, Machine Learning",
                "priority_companies": "VectorForge",
                "min_match_score": 50.0,
                "automation_mode": "full_autopilot",
            },
        ).raise_for_status()
        second_scan = client.post("/copilot/scan", json={}).json()
        assert second_scan["auto_applied_count"] >= 1
        assert second_scan["unread_count"] == 0
        top = second_scan["notifications"][0]
        assert "VectorForge" in top["company"]
        assert top["is_priority_company"] is True
        assert top["status"] == "applied"
