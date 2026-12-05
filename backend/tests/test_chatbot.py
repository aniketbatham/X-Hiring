from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_chat_endpoint_offline_and_profile_context(tmp_path, monkeypatch) -> None:
    db_file = tmp_path / "chat_test.db"
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(db_file))
    client = TestClient(app)

    # Guest mode question about match score
    resp = client.post(
        "/chat",
        json={
            "message": "How does X Hiring calculate my match score?",
            "history": [],
            "context_tab": "overview",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "offline_fallback"
    assert "matcher.py" in data["reply"]
    assert data["suggested_tab"] == "analyzer"

    # Authenticated user context included in reply
    demo = client.post("/auth/demo").json()
    token = demo["token"]
    resp_auth = client.post(
        "/chat",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "message": "How does Smart Copilot auto-tailor resumes?",
            "history": [{"role": "user", "content": "hi"}],
            "context_tab": "copilot",
        },
    )
    assert resp_auth.status_code == 200
    auth_data = resp_auth.json()
    assert "Alex Chen" in auth_data["reply"]
    assert auth_data["suggested_tab"] == "copilot"
