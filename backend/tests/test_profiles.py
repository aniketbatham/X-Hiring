from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_profile_register_login_update_and_isolation(tmp_path, monkeypatch) -> None:
    db_file = tmp_path / "profiles_test.db"
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(db_file))
    client = TestClient(app)

    # Unauthenticated /profile should return 401
    assert client.get("/profile").status_code == 401

    # Register User A
    reg_a = client.post(
        "/auth/register",
        json={
            "email": "alice@example.com",
            "password": "password123",
            "full_name": "Alice Tester",
            "headline": "ML Engineer",
            "degree": "B.S. CS",
            "graduation_year": "2026",
            "location": "Remote",
            "skills": ["Python", "FastAPI", "React"],
            "target_roles": "ML Engineer",
        },
    )
    assert reg_a.status_code == 201
    data_a = reg_a.json()
    token_a = data_a["token"]
    assert data_a["user"]["email"] == "alice@example.com"
    assert "python" in data_a["user"]["skills"]

    # Duplicate email rejected
    dup = client.post(
        "/auth/register",
        json={
            "email": "alice@example.com",
            "password": "password123",
            "full_name": "Alice Duplicate",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    # Valid login works
    good_login = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "password123"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["user"]["full_name"] == "Alice Tester"

    # Register User B
    reg_b = client.post(
        "/auth/register",
        json={
            "email": "bob@example.com",
            "password": "password456",
            "full_name": "Bob Builder",
            "skills": ["Docker", "SQL"],
        },
    )
    assert reg_b.status_code == 201
    token_b = reg_b.json()["token"]

    # Create application as User A
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}
    app_a = client.post(
        "/applications",
        headers=headers_a,
        json={"company": "VectorForge AI", "role": "ML Intern", "status": "Applied"},
    )
    assert app_a.status_code == 201

    # User A sees 1 application; User B sees 0
    list_a = client.get("/applications", headers=headers_a).json()
    list_b = client.get("/applications", headers=headers_b).json()
    assert list_a["analytics"]["total"] == 1
    assert list_b["analytics"]["total"] == 0

    # Update User A profile and check stats + copilot sync
    upd_a = client.put(
        "/profile",
        headers=headers_a,
        json={
            "full_name": "Alice Updated",
            "headline": "Senior AI Candidate",
            "degree": "M.S. AI",
            "graduation_year": "2027",
            "location": "San Francisco",
            "bio": "Focused on LLM evaluation.",
            "skills": ["Python", "PyTorch", "Docker"],
            "target_roles": "AI Engineer",
            "projects_summary": "Built evaluation harness.",
            "min_match_score": 60.0,
            "automation_mode": "full_autopilot",
            "portfolio_url": "https://alice.dev",
            "github_url": "https://github.com/alice",
            "linkedin_url": "https://linkedin.com/in/alice",
            "avatar_color": "#0f766e",
        },
    )
    assert upd_a.status_code == 200
    updated_user = upd_a.json()
    assert updated_user["full_name"] == "Alice Updated"
    assert updated_user["stats"]["applications_count"] == 1
    assert updated_user["avatar_color"] == "#0f766e"

    copilot_a = client.get("/copilot/profile", headers=headers_a)
    assert copilot_a.status_code == 200
    assert copilot_a.json()["full_name"] == "Alice Updated"
    assert copilot_a.json()["automation_mode"] == "full_autopilot"

    # Demo profile endpoint works
    demo = client.post("/auth/demo")
    assert demo.status_code == 200
    assert demo.json()["user"]["email"] == "alex.chen@xhiring.dev"
