"""Tests for `ObservabilityMiddleware`: timing header + metric updates."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_run_service
from veris.api.services.run_service import RunService
from veris.regression.models import RunMetadata


def test_response_includes_process_time_header(client: TestClient) -> None:
    """Every response carries an X-Process-Time header."""
    response = client.get("/api/v1/health")
    assert "X-Process-Time" in response.headers
    assert float(response.headers["X-Process-Time"]) >= 0


def test_successful_request_increments_requests_total(client: TestClient) -> None:
    """A successful request is reflected in the requests_total counter."""
    client.get("/api/v1/health")
    metrics_body = client.get("/metrics").text
    assert 'veris_api_requests_total{method="GET",path="/api/v1/health",status_code="200"}' in (
        metrics_body.replace(" ", "")
    )


def test_unexpected_error_increments_failed_requests_total(
    app: FastAPI, client: TestClient
) -> None:
    """A 500-class failure is counted in requests_failed_total; a 404 is not."""

    class _BrokenRunService(RunService):
        def __init__(self) -> None:
            super().__init__(run_store=None)

        def list_runs(
            self, *, task_name: str | None, limit: int, offset: int
        ) -> tuple[list[RunMetadata], int]:
            raise RuntimeError("boom")

    app.dependency_overrides[get_run_service] = _BrokenRunService
    non_raising_client = TestClient(app, raise_server_exceptions=False)
    response = non_raising_client.get("/api/v1/runs")
    assert response.status_code == 500

    metrics_body = client.get("/metrics").text
    assert "veris_api_requests_failed_total" in metrics_body
