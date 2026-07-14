"""Tests for the /runs resource endpoints, using a mocked `RunService`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_run_service
from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.services.run_service import RunService
from veris.evaluation.models import PredictionRecord
from veris.regression.models import RunMetadata
from veris.storage.exceptions import RunNotFoundInStoreError


def _make_metadata(run_id: str = "run-1") -> RunMetadata:
    now = datetime.now(UTC)
    return RunMetadata(
        run_id=run_id,
        task_name="email_classification",
        model="gpt-4o-mini",
        provider="mock",
        started_at=now,
        completed_at=now,
        total_records=10,
        successful_predictions=10,
        failed_predictions=0,
        metric_values={"accuracy": 0.9},
        artifact_dir="artifacts/run-1",
        labels=["baseline"],
    )


class _FakeRunService(RunService):
    """A `RunService` double that never touches a real `RunStore`."""

    def __init__(self, runs: list[RunMetadata] | None = None, *, unavailable: bool = False) -> None:
        super().__init__(run_store=None)
        self._runs = runs or []
        self._unavailable = unavailable
        self.deleted_ids: list[str] = []

    def list_runs(
        self, *, task_name: str | None, limit: int, offset: int
    ) -> tuple[list[RunMetadata], int]:
        if self._unavailable:
            raise ServiceUnavailableAPIError("not configured")
        matching = [r for r in self._runs if task_name is None or r.task_name == task_name]
        return matching[offset : offset + limit], len(matching)

    def get_run(self, run_id: str) -> RunMetadata:
        for run in self._runs:
            if run.run_id == run_id:
                return run
        raise RunNotFoundInStoreError(f"no such run {run_id!r}")

    def delete_run(self, run_id: str) -> None:
        if run_id not in {r.run_id for r in self._runs}:
            raise RunNotFoundInStoreError(f"no such run {run_id!r}")
        self.deleted_ids.append(run_id)

    def get_predictions(self, run_id: str) -> list[PredictionRecord]:
        if run_id not in {r.run_id for r in self._runs}:
            raise RunNotFoundInStoreError(f"no such run {run_id!r}")
        return [
            PredictionRecord(
                record_id="rec-1",
                input={"text": "hello"},
                expected_output={"label": "a"},
                actual_output={"label": "a"},
                latency_ms=42.0,
                input_tokens=10,
                output_tokens=5,
                total_tokens=15,
                estimated_cost=0.001,
                timestamp=datetime.now(UTC),
            )
        ]


@pytest.fixture
def fake_run_service() -> _FakeRunService:
    """A fake service seeded with two runs across two tasks."""
    return _FakeRunService([_make_metadata("run-1"), _make_metadata("run-2")])


def _override(app: FastAPI, service: RunService) -> None:
    app.dependency_overrides[get_run_service] = lambda: service


def test_list_runs_returns_paginated_summaries(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """GET /runs returns a paginated list of run summaries."""
    _override(app, fake_run_service)
    response = client.get("/api/v1/runs")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2
    assert body["items"][0]["run_id"] == "run-1"


def test_list_runs_honors_limit_and_offset(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """GET /runs?limit=1&offset=1 returns exactly the second run."""
    _override(app, fake_run_service)
    response = client.get("/api/v1/runs", params={"limit": 1, "offset": 1})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert [item["run_id"] for item in body["items"]] == ["run-2"]


def test_get_run_returns_detail(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """GET /runs/{run_id} returns the full run detail."""
    _override(app, fake_run_service)
    response = client.get("/api/v1/runs/run-1")
    assert response.status_code == 200
    assert response.json()["artifact_dir"] == "artifacts/run-1"


def test_get_run_404_when_missing(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """GET /runs/{run_id} 404s for an unknown run id."""
    _override(app, fake_run_service)
    response = client.get("/api/v1/runs/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error_code"] == "not_found"


def test_delete_run_succeeds(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """DELETE /runs/{run_id} deletes the run and reports it."""
    _override(app, fake_run_service)
    response = client.delete("/api/v1/runs/run-1")
    assert response.status_code == 200
    assert response.json() == {"run_id": "run-1", "deleted": True}
    assert fake_run_service.deleted_ids == ["run-1"]


def test_delete_run_404_when_missing(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """DELETE /runs/{run_id} 404s for an unknown run id."""
    _override(app, fake_run_service)
    response = client.delete("/api/v1/runs/does-not-exist")
    assert response.status_code == 404


def test_list_runs_503_when_storage_not_configured(app: FastAPI, client: TestClient) -> None:
    """GET /runs reports 503 when persistence is not configured."""
    _override(app, _FakeRunService(unavailable=True))
    response = client.get("/api/v1/runs")
    assert response.status_code == 503
    assert response.json()["error_code"] == "service_unavailable"


def test_get_run_predictions_returns_every_record(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """GET /runs/{run_id}/predictions returns the run's per-record predictions."""
    _override(app, fake_run_service)
    response = client.get("/api/v1/runs/run-1/predictions")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["record_id"] == "rec-1"
    assert body[0]["actual_output"] == {"label": "a"}


def test_get_run_predictions_404_when_missing(
    app: FastAPI, client: TestClient, fake_run_service: _FakeRunService
) -> None:
    """GET /runs/{run_id}/predictions 404s for an unknown run id."""
    _override(app, fake_run_service)
    response = client.get("/api/v1/runs/does-not-exist/predictions")
    assert response.status_code == 404
