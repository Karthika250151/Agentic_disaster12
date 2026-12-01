"""API tests: authN/authZ, validation, workflow. Require fastapi + httpx (see requirements-dev.txt)."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@pytest.fixture()
def client():
    return TestClient(create_app(Settings(auth_mode="dev", seed_demo=True)))


def H(role):
    return {"Authorization": f"Bearer dev:{role}:u1"}


W = {"weather": {"rainfall_mm_24h": 100, "forecast_mm_72h": 150, "elevation_m": 20, "historical_flood_events": 5}}


def test_health_is_public(client):
    assert client.get("/health").json()["status"] == "ok"


def test_unauthenticated_and_bad_tokens_rejected(client):
    assert client.get("/api/events").status_code == 401
    assert client.get("/api/events", headers={"Authorization": "Bearer dev:ROOT:x"}).status_code == 401


def test_viewer_cannot_analyze_or_approve(client):
    assert client.post("/api/prediction/analyze", json=W, headers=H("VIEWER")).status_code == 403
    assert client.post("/api/rescue/approve", json={"plan_id": "x"}, headers=H("ANALYST")).status_code == 403


def test_prediction_and_validation(client):
    r = client.post("/api/prediction/analyze", json=W, headers=H("ANALYST"))
    assert r.status_code == 200 and r.json()["level"] == "HIGH"
    assert client.post("/api/prediction/analyze", json={"weather": {"rainfall_mm_24h": -5}}, headers=H("ANALYST")).status_code == 422
    assert client.post("/api/prediction/analyze", json={"weather": {"rainfall_mm_24h": 5}}, headers=H("ANALYST")).status_code == 422
    assert client.post("/api/prediction/analyze", json={**W, "evil": 1}, headers=H("ANALYST")).status_code == 422


def test_agent_to_approval_workflow_stores_decision(client):
    run = client.post("/api/agents/analyze", json={"event_id": "demo-chennai-001"}, headers=H("ANALYST")).json()
    assert run["complete"]
    r = client.post("/api/rescue/approve", json={"plan_id": run["plan_id"], "notes": "ok", "allocation_overrides": {"z1": {"boats": 1}}}, headers=H("OPERATOR"))
    assert r.status_code == 200 and r.json()["status"] == "APPROVED"
    assert client.post("/api/rescue/reject", json={"plan_id": run["plan_id"]}, headers=H("OPERATOR")).status_code == 409
    assert len(client.get("/api/rescue/decisions", headers=H("VIEWER")).json()) == 1


def test_sos_privacy(client):
    body = {"category": "medical", "severity": "high", "description": "need help", "contact": "555-0100"}
    assert client.post("/api/sos", json=body, headers=H("VIEWER")).status_code == 201
    assert client.get("/api/sos", headers=H("VIEWER")).status_code == 403
    assert client.get("/api/sos", headers=H("ANALYST")).status_code == 403
    assert len(client.get("/api/sos", headers=H("OPERATOR")).json()) == 1


def test_upload_rejects_disguised_file(client):
    r = client.post("/api/detection/upload", files={"file": ("x.jpg", b"MZ\x90\x00" + b"0" * 100, "image/jpeg")}, headers=H("ANALYST"))
    assert r.status_code == 400


def test_export_geojson_and_csv(client):
    g = client.post("/api/reports/export", json={"event_id": "demo-chennai-001", "format": "geojson"}, headers=H("VIEWER"))
    assert g.json()["type"] == "FeatureCollection"
    assert client.post("/api/reports/export", json={"event_id": "demo-chennai-001", "format": "csv"}, headers=H("VIEWER")).text.startswith("class,")


def test_plans_listed_for_viewers_after_run(client):
    client.post("/api/agents/analyze", json={"event_id": "demo-chennai-001"}, headers=H("ANALYST"))
    plans = client.get("/api/rescue/plans", headers=H("VIEWER")).json()
    assert plans[0]["status"] == "PENDING_APPROVAL" and plans[0]["requires_human_approval"] is True
