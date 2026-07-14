"""Tests for the health/readiness/version endpoints. Never require authentication."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_health_service
from veris.api.services.health_service import HealthService, ReadinessResult


def test_health_returns_ok(client: TestClient) -> None:
    """GET /health always reports ok."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_ready_when_run_store_responds(client: TestClient) -> None:
    """GET /ready reports ready when the configured RunStore responds."""
    response = client.get("/api/v1/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["checks"] == [{"name": "run_store", "healthy": True, "detail": None}]


def test_ready_reports_503_when_a_check_fails(app: FastAPI, client: TestClient) -> None:
    """GET /ready returns 503 and status=not_ready when a dependency check fails."""

    class _FailingHealthService(HealthService):
        def __init__(self) -> None:
            super().__init__(run_store=None)

        def check_readiness(self) -> list[ReadinessResult]:
            return [ReadinessResult(name="run_store", healthy=False, detail="boom")]

    app.dependency_overrides[get_health_service] = lambda: _FailingHealthService()
    response = client.get("/api/v1/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"


def test_version_reports_configured_values(client: TestClient) -> None:
    """GET /version reports the API's own version/environment settings."""
    response = client.get("/api/v1/version")
    assert response.status_code == 200
    body = response.json()
    assert body["api_version"] == "v1"
    assert body["version"]
    assert body["environment"]


def test_version_reports_release_metadata(client: TestClient) -> None:
    """GET /version also reports schema/migration version (Phase 12 Part G)."""
    body = client.get("/api/v1/version").json()
    assert isinstance(body["schema_version"], int)
    assert isinstance(body["migration_version"], int)
    assert "git_sha" in body
    assert "build_timestamp" in body


def test_health_endpoints_do_not_require_authentication(client: TestClient) -> None:
    """Health endpoints respond without any Authorization/X-API-Key header."""
    for path in ("/api/v1/health", "/api/v1/ready", "/api/v1/version"):
        assert client.get(path).status_code != 401
