"""Tests for single-port app serving, /api prefix middleware, and PWA assets."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import FRONTEND_DIST_DIR, app

client = TestClient(app)


def test_api_prefix_routes_match_unprefixed_routes() -> None:
    direct = client.get("/health")
    prefixed = client.get("/api/health")
    assert direct.status_code == 200
    assert prefixed.status_code == 200
    assert prefixed.json() == direct.json()

    match_resp = client.post(
        "/api/match",
        json={
            "resume_text": "Python, SQL, Excel",
            "job_description": "Required: Python, SQL, Excel, AWS, Docker",
        },
    )
    assert match_resp.status_code == 200
    assert match_resp.json()["score"] == 60.0


def test_root_and_pwa_assets_when_built() -> None:
    root_resp = client.get("/")
    assert root_resp.status_code == 200

    if (FRONTEND_DIST_DIR / "index.html").is_file():
        assert "text/html" in root_resp.headers.get("content-type", "")
        manifest_resp = client.get("/manifest.webmanifest")
        assert manifest_resp.status_code == 200
        assert manifest_resp.json()["short_name"] == "HireTrack AI"

        sw_resp = client.get("/sw.js")
        assert sw_resp.status_code == 200

        icon_resp = client.get("/icon-192.png")
        assert icon_resp.status_code == 200
        assert icon_resp.content.startswith(b"\x89PNG")
