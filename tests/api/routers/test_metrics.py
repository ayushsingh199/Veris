"""Tests for the unversioned, unauthenticated `GET /metrics` endpoint."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_metrics_endpoint_returns_prometheus_text_format(client: TestClient) -> None:
    """GET /metrics returns a Prometheus-compatible text body."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]


def test_metrics_reflects_requests_already_made(client: TestClient) -> None:
    """Metrics recorded by ObservabilityMiddleware show up in the exposition output."""
    client.get("/api/v1/health")
    response = client.get("/metrics")
    assert "veris_api_requests_total" in response.text


def test_metrics_endpoint_does_not_require_authentication(client: TestClient) -> None:
    """GET /metrics responds without any Authorization/X-API-Key header."""
    assert client.get("/metrics").status_code != 401
