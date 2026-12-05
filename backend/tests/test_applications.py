"""Tests for M3 SQLite application persistence and analytics."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_applications_crud_analytics_and_restart_persistence(
    tmp_path: Path,
    monkeypatch,
) -> None:
    db_file = tmp_path / "test_hiretrack.db"
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(db_file))

    with TestClient(app) as client:
        # Initially empty
        empty_resp = client.get("/applications")
        assert empty_resp.status_code == 200
        assert empty_resp.json()["analytics"]["total"] == 0

        # Create two records
        create_one = client.post(
            "/applications",
            json={
                "company": "Acme Analytics",
                "role": "Data Analyst Intern",
                "status": "Saved",
                "match_score": 75.0,
                "notes": "Strong SQL overlap",
            },
        )
        assert create_one.status_code == 201
        first = create_one.json()

        create_two = client.post(
            "/applications",
            json={
                "company": "CloudNine",
                "role": "Backend Intern",
                "status": "Applied",
            },
        )
        assert create_two.status_code == 201
        second = create_two.json()

        # Update first record status
        patch_resp = client.patch(
            f"/applications/{first['id']}",
            json={"status": "Interviewing", "notes": "Phone screen scheduled"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["status"] == "Interviewing"

        # Delete second record
        del_resp = client.delete(f"/applications/{second['id']}")
        assert del_resp.status_code == 200
        assert del_resp.json() == {"deleted": True, "id": second["id"]}

    # Simulate backend restart with fresh TestClient against same DB path
    with TestClient(app) as restarted_client:
        list_resp = restarted_client.get("/applications")
        assert list_resp.status_code == 200
        data = list_resp.json()
        assert len(data["items"]) == 1
        assert data["items"][0]["company"] == "Acme Analytics"
        assert data["items"][0]["status"] == "Interviewing"
        assert data["analytics"]["total"] == 1
        assert data["analytics"]["by_status"]["Interviewing"] == 1
        assert data["analytics"]["by_status"]["Applied"] == 0


def test_application_validation_and_404(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HIRETRACK_DB_PATH", str(tmp_path / "validation.db"))
    with TestClient(app) as client:
        bad_status = client.post(
            "/applications",
            json={"company": "TestCo", "role": "SWE", "status": "UnknownStage"},
        )
        assert bad_status.status_code == 422

        missing_patch = client.patch("/applications/9999", json={"status": "Applied"})
        assert missing_patch.status_code == 404

        missing_delete = client.delete("/applications/9999")
        assert missing_delete.status_code == 404
