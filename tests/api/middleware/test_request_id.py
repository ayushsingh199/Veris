"""Tests for `RequestIDMiddleware`."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_response_includes_generated_request_id(client: TestClient) -> None:
    """A request with no X-Request-ID header gets one generated and echoed back."""
    response = client.get("/api/v1/health")
    assert "X-Request-ID" in response.headers
    assert response.headers["X-Request-ID"]


def test_response_echoes_caller_supplied_request_id(client: TestClient) -> None:
    """A caller-supplied X-Request-ID is preserved rather than replaced."""
    response = client.get("/api/v1/health", headers={"X-Request-ID": "my-custom-id"})
    assert response.headers["X-Request-ID"] == "my-custom-id"


def test_error_responses_also_carry_a_request_id(client: TestClient) -> None:
    """Even a 404 response includes a correlated request id in its body."""
    response = client.get("/api/v1/runs/does-not-exist", headers={"X-Request-ID": "err-id"})
    assert response.headers["X-Request-ID"] == "err-id"
    assert response.json()["request_id"] == "err-id"
