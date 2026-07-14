"""Tests for `SecurityHeadersMiddleware`."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_response_includes_defensive_security_headers(client: TestClient) -> None:
    """Every response carries the standard set of defensive headers."""
    response = client.get("/api/v1/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert "Permissions-Policy" in response.headers
