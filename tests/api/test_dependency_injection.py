"""Tests for the DI provider functions themselves (Part E), independent of dependency_overrides.

Every router test elsewhere in this suite overrides its service dependency
for isolation — these tests instead exercise the *real* provider chain
(the default `client`/`app` fixtures, with no overrides) to make sure the
wiring in `veris.api.dependencies` actually works end to end, not just the
routers/services in isolation.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from starlette.requests import Request as StarletteRequest

from veris.api.dependencies.common import get_resource_metadata
from veris.api.dependencies.logging import get_request_logger


def test_regressions_router_works_through_the_real_di_chain(client: TestClient) -> None:
    """GET /regressions/{id} exercises the real get_regression_service provider (no override)."""
    response = client.get("/api/v1/regressions/does-not-exist")
    assert response.status_code == 404


def test_regressions_list_works_through_the_real_di_chain(client: TestClient) -> None:
    """GET /regressions exercises the real get_regression_service provider (no override)."""
    response = client.get("/api/v1/regressions")
    assert response.status_code == 200
    assert response.json()["total"] == 0


def _make_request(app: FastAPI, *, request_id: str | None = None) -> Request:
    """Build a minimal Starlette Request bound to `app`, for direct dependency tests."""
    scope = {"type": "http", "app": app, "headers": []}
    request = StarletteRequest(scope)
    if request_id is not None:
        request.state.request_id = request_id
    return request


def test_get_resource_metadata_includes_the_request_id(app: FastAPI) -> None:
    """get_resource_metadata() reads request.state.request_id when present."""
    request = _make_request(app, request_id="abc-123")
    metadata = get_resource_metadata(request)
    assert metadata.request_id == "abc-123"
    assert metadata.generated_at is not None


def test_get_resource_metadata_defaults_request_id_to_none(app: FastAPI) -> None:
    """get_resource_metadata() tolerates a request with no request_id set yet."""
    request = _make_request(app)
    assert get_resource_metadata(request).request_id is None


def test_get_request_logger_binds_the_request_id(app: FastAPI) -> None:
    """get_request_logger() returns a LoggerAdapter carrying the request id."""
    request = _make_request(app, request_id="log-id")
    adapter = get_request_logger(request)
    assert isinstance(adapter, logging.LoggerAdapter)
    assert adapter.extra is not None
    assert adapter.extra["request_id"] == "log-id"
