"""Tests for `GET /api/v1/config`."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from veris.api.app import create_app
from veris.api.config import APISettings


def test_get_config_returns_sanitized_snapshot(client: TestClient) -> None:
    """GET /config reports environment/log/auth fields without leaking secrets."""
    response = client.get("/api/v1/config")
    assert response.status_code == 200
    body = response.json()
    assert body["auth_mode"] == "none"
    assert body["storage_backend_configured"] is True
    assert "notifications_enabled_channels" in body
    assert "notifications_slack_configured" in body
    assert "webhook_url" not in body
    assert "api_keys" not in body


def test_get_config_reports_api_key_auth_mode(tmp_path: Path) -> None:
    """GET /config reflects auth_mode='api_key' when configured."""
    settings = APISettings(
        database_url=f"sqlite:///{tmp_path / 'veris.db'}", auth_mode="api_key", api_keys=["k1"]
    )
    app = create_app(settings)
    client = TestClient(app)
    response = client.get("/api/v1/config", headers={"X-API-Key": "k1"})
    assert response.status_code == 200
    assert response.json()["auth_mode"] == "api_key"


def test_get_config_requires_authentication_when_api_key_mode(tmp_path: Path) -> None:
    """GET /config is protected like every other resource endpoint."""
    settings = APISettings(
        database_url=f"sqlite:///{tmp_path / 'veris.db'}", auth_mode="api_key", api_keys=["k1"]
    )
    app = create_app(settings)
    client = TestClient(app)
    response = client.get("/api/v1/config")
    assert response.status_code == 401
