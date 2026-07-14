"""Tests for the /evaluations resource endpoints, using mocked services."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.storage.conftest import make_result
from veris.api.app import create_app
from veris.api.config import APISettings
from veris.api.dependencies.services import get_evaluation_service, get_report_service
from veris.api.services.evaluation_service import EvaluationService
from veris.api.services.report_service import ReportService
from veris.evaluation.models import EvaluationTask
from veris.evaluation.results import EvaluationResult
from veris.storage.exceptions import RunNotFoundInStoreError


class _FakeEvaluationService(EvaluationService):
    """An `EvaluationService` double that never touches a real `EvaluationRunner`."""

    def __init__(self, result: EvaluationResult) -> None:
        self._result = result
        self.persisted: list[EvaluationResult] = []
        self.received_task: EvaluationTask | None = None

    async def run_evaluation(self, task: EvaluationTask) -> EvaluationResult:
        self.received_task = task
        return self._result

    def persist(self, result: EvaluationResult) -> None:
        self.persisted.append(result)

    def get_evaluation(self, run_id: str) -> EvaluationResult:
        if run_id != self._result.run_id:
            raise RunNotFoundInStoreError(f"no such run {run_id!r}")
        return self._result


class _NoopReportService(ReportService):
    """A `ReportService` double whose background pre-generation is a no-op."""

    def __init__(self) -> None:
        self.cached_ids: list[str] = []

    def generate_and_cache(self, run_id: str) -> None:
        self.cached_ids.append(run_id)


@pytest.fixture
def fake_evaluation_service() -> _FakeEvaluationService:
    """A fake service returning one fixed, successful evaluation result."""
    return _FakeEvaluationService(make_result("run-42"))


def _override(
    app: FastAPI, evaluation_service: EvaluationService, report_service: ReportService
) -> None:
    app.dependency_overrides[get_evaluation_service] = lambda: evaluation_service
    app.dependency_overrides[get_report_service] = lambda: report_service


def test_create_evaluation_returns_201_with_result(
    app: FastAPI, client: TestClient, fake_evaluation_service: _FakeEvaluationService
) -> None:
    """POST /evaluations runs the task and returns its result."""
    report_service = _NoopReportService()
    _override(app, fake_evaluation_service, report_service)

    payload = {
        "task_name": "email_classification",
        "model": "gpt-4o-mini",
        "provider": "mock",
        "metrics": ["accuracy"],
    }
    response = client.post("/api/v1/evaluations", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["run_id"] == "run-42"
    assert fake_evaluation_service.received_task is not None
    assert fake_evaluation_service.received_task.task_name == "email_classification"


def test_create_evaluation_schedules_persistence_and_report_generation(
    app: FastAPI, client: TestClient, fake_evaluation_service: _FakeEvaluationService
) -> None:
    """POST /evaluations persists the run and pre-generates its report as background tasks."""
    report_service = _NoopReportService()
    _override(app, fake_evaluation_service, report_service)

    payload = {"task_name": "t", "model": "m", "metrics": ["accuracy"]}
    client.post("/api/v1/evaluations", json=payload)

    assert [r.run_id for r in fake_evaluation_service.persisted] == ["run-42"]
    assert report_service.cached_ids == ["run-42"]


def test_create_evaluation_rejects_empty_metrics(app: FastAPI, client: TestClient) -> None:
    """POST /evaluations 422s when metrics is empty."""
    payload = {"task_name": "t", "model": "m", "metrics": []}
    response = client.post("/api/v1/evaluations", json=payload)
    assert response.status_code == 422
    assert response.json()["error_code"] == "validation_error"


def test_get_evaluation_returns_previously_run_result(
    app: FastAPI, client: TestClient, fake_evaluation_service: _FakeEvaluationService
) -> None:
    """GET /evaluations/{run_id} retrieves a previously run evaluation."""
    _override(app, fake_evaluation_service, _NoopReportService())
    response = client.get("/api/v1/evaluations/run-42")
    assert response.status_code == 200
    assert response.json()["run_id"] == "run-42"


def test_get_evaluation_404_when_missing(
    app: FastAPI, client: TestClient, fake_evaluation_service: _FakeEvaluationService
) -> None:
    """GET /evaluations/{run_id} 404s for an unknown run id."""
    _override(app, fake_evaluation_service, _NoopReportService())
    response = client.get("/api/v1/evaluations/does-not-exist")
    assert response.status_code == 404


def test_evaluations_require_authentication(tmp_path: Path) -> None:
    """POST /evaluations is protected when auth_mode='api_key'."""
    protected_app = create_app(
        APISettings(
            database_url=f"sqlite:///{tmp_path / 'v.db'}", auth_mode="api_key", api_keys=["k"]
        )
    )
    protected_client = TestClient(protected_app)
    response = protected_client.post(
        "/api/v1/evaluations", json={"task_name": "t", "model": "m", "metrics": ["accuracy"]}
    )
    assert response.status_code == 401
