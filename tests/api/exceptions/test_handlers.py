"""Tests for the registered exception handlers, mapping internal exceptions to HTTP responses."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_regression_service, get_run_service
from veris.api.exceptions.api_exceptions import ConflictAPIError, NotFoundAPIError
from veris.api.services.regression_service import RegressionService
from veris.api.services.run_service import RunService
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.regression.models import RunMetadata
from veris.regression.reports import RegressionResult
from veris.storage.exceptions import (
    ComparisonNotFoundInStoreError,
    DuplicateRunError,
    RunNotFoundInStoreError,
    StorageError,
)


class _RaisingRunService(RunService):
    """A `RunService` double that always raises a given exception."""

    def __init__(self, exc: Exception) -> None:
        super().__init__(run_store=None)
        self._exc = exc

    def get_run(self, run_id: str) -> RunMetadata:
        raise self._exc

    def delete_run(self, run_id: str) -> None:
        raise self._exc


class _RaisingRegressionService(RegressionService):
    """A `RegressionService` double that always raises a given exception."""

    def __init__(self, exc: Exception) -> None:
        super().__init__(comparison_repository=None)
        self._exc = exc

    def get_regression(self, comparison_id: str) -> RegressionResult:
        raise self._exc


def test_api_error_maps_to_its_own_status_and_error_code(app: FastAPI, client: TestClient) -> None:
    """A raised APIError subclass maps to its declared status_code/error_code."""
    app.dependency_overrides[get_run_service] = lambda: _RaisingRunService(
        NotFoundAPIError("custom not found")
    )
    response = client.get("/api/v1/runs/x")
    assert response.status_code == 404
    assert response.json()["error_code"] == "not_found"
    assert response.json()["message"] == "custom not found"


def test_conflict_api_error_maps_to_409(app: FastAPI, client: TestClient) -> None:
    """ConflictAPIError maps to HTTP 409."""
    app.dependency_overrides[get_run_service] = lambda: _RaisingRunService(
        ConflictAPIError("already exists")
    )
    response = client.delete("/api/v1/runs/x")
    assert response.status_code == 409
    assert response.json()["error_code"] == "conflict"


@pytest.mark.parametrize(
    "exc",
    [
        RunNotFoundInStoreError("no such run"),
        DatasetNotFoundError("no such dataset"),
    ],
)
def test_domain_not_found_exceptions_map_to_404(
    app: FastAPI, client: TestClient, exc: Exception
) -> None:
    """Every internal 'not found' exception maps to a 404 with error_code='not_found'."""
    app.dependency_overrides[get_run_service] = lambda: _RaisingRunService(exc)
    response = client.get("/api/v1/runs/x")
    assert response.status_code == 404
    assert response.json()["error_code"] == "not_found"


def test_duplicate_run_error_maps_to_409(app: FastAPI, client: TestClient) -> None:
    """DuplicateRunError maps to HTTP 409."""
    app.dependency_overrides[get_run_service] = lambda: _RaisingRunService(
        DuplicateRunError("duplicate")
    )
    response = client.delete("/api/v1/runs/x")
    assert response.status_code == 409
    assert response.json()["error_code"] == "conflict"


def test_comparison_not_found_maps_to_404_via_regressions_router(
    app: FastAPI, client: TestClient
) -> None:
    """A regression-service-raised not-found exception also maps to 404."""
    app.dependency_overrides[get_regression_service] = lambda: _RaisingRegressionService(
        ComparisonNotFoundInStoreError("no such comparison")
    )
    response = client.get("/api/v1/regressions/x")
    assert response.status_code == 404


def test_validation_error_returns_422_with_details(client: TestClient) -> None:
    """A schema validation failure returns 422 with a details.errors list."""
    response = client.post(
        "/api/v1/evaluations", json={"task_name": "", "model": "m", "metrics": []}
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error_code"] == "validation_error"
    assert "errors" in body["details"]


def test_task_not_registered_maps_to_400_bad_request(client: TestClient) -> None:
    """An unregistered task_name maps to a 400 with error_code='bad_request'."""
    response = client.post(
        "/api/v1/evaluations",
        json={"task_name": "no_such_task", "model": "m", "metrics": ["accuracy"]},
    )
    assert response.status_code == 400
    assert response.json()["error_code"] == "bad_request"


def test_storage_error_maps_to_502(app: FastAPI, client: TestClient) -> None:
    """A raw StorageError (not a more specific subclass) maps to 502."""
    app.dependency_overrides[get_run_service] = lambda: _RaisingRunService(
        StorageError("connection pool exhausted")
    )
    response = client.get("/api/v1/runs/x")
    assert response.status_code == 502
    assert response.json()["error_code"] == "storage_error"
    assert "connection pool exhausted" not in response.text


def test_unknown_route_returns_404_via_http_exception_handler(client: TestClient) -> None:
    """A path that matches no route returns a 404 shaped as ErrorResponse."""
    response = client.get("/api/v1/no-such-route")
    assert response.status_code == 404
    assert response.json()["error_code"] == "http_error"


def test_unexpected_exception_never_leaks_a_traceback(app: FastAPI) -> None:
    """An unexpected exception returns a generic 500 message, never a stack trace.

    Uses a `raise_server_exceptions=False` client: the default TestClient
    re-raises the original exception for debugging even when the app's own
    registered handler already produced a safe response — exactly the
    real-server behavior this test wants to observe.
    """
    app.dependency_overrides[get_run_service] = lambda: _RaisingRunService(
        RuntimeError("secret detail")
    )
    client = TestClient(app, raise_server_exceptions=False)
    response = client.get("/api/v1/runs/x")
    assert response.status_code == 500
    body = response.json()
    assert body["error_code"] == "internal_error"
    assert "secret detail" not in response.text
    assert "Traceback" not in response.text
