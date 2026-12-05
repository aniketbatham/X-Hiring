from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_chat_endpoint_offline_and_profile_context(tmp_path, monkeypatch) -> None:
    db_file = tmp_path / "chat_test.db"
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(db_file))
    monkeypatch.setenv("AI_ENABLED", "false")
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


def test_openrouter_structured_ai_live_path_mocked(monkeypatch) -> None:
    from app.config import Settings
    from app.schemas import ChatRequest
    from app.services.chatbot import generate_chat_reply
    from pathlib import Path

    class _FakeResp:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"reply": "**OpenRouter AI:** Focus on FastAPI + Docker projects.", "suggested_tab": "coach"}'
                        }
                    }
                ]
            }

    monkeypatch.setattr("app.services.gemini_client.httpx.post", lambda *args, **kwargs: _FakeResp())
    cfg = Settings(
        service_name="hiretrack-ai",
        db_path=Path("/tmp/unused.db"),
        ai_enabled=True,
        gemini_model="gemini-3.5-flash-lite",
        ai_timeout_seconds=10.0,
        gemini_api_key=None,
        openrouter_api_key="sk-or-test-key",
        openrouter_model="google/gemini-4-neon",
    )
    res = generate_chat_reply(ChatRequest(message="How should I prepare?"), settings=cfg)
    assert res.mode == "gemini"
    assert res.model == "google/gemini-4-neon"
    assert "OpenRouter AI" in res.reply
    assert res.suggested_tab == "coach"
