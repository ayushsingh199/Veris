"""Tests for the /regressions resource endpoints, using a mocked `RegressionService`."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.storage.conftest import make_regression_result
from veris.api.dependencies.services import get_regression_service
from veris.api.services.regression_service import RegressionService
from veris.regression.reports import RegressionResult
from veris.storage.exceptions import ComparisonNotFoundInStoreError


class _FakeRegressionService(RegressionService):
    """A `RegressionService` double that never touches a real `ComparisonRepository`."""

    def __init__(self, comparisons: dict[str, RegressionResult]) -> None:
        super().__init__(comparison_repository=None)
        self._comparisons = comparisons

    def list_regressions(
        self, *, task_name: str | None, severity: str | None, limit: int, offset: int
    ) -> tuple[list[tuple[str, RegressionResult]], int]:
        items = list(self._comparisons.items())
        if severity is not None:
            items = [(cid, r) for cid, r in items if r.summary.overall_severity == severity]
        return items[offset : offset + limit], len(items)

    def get_regression(self, comparison_id: str) -> RegressionResult:
        try:
            return self._comparisons[comparison_id]
        except KeyError as exc:
            raise ComparisonNotFoundInStoreError(f"no such comparison {comparison_id!r}") from exc


@pytest.fixture
def fake_regression_service() -> _FakeRegressionService:
    """A fake service seeded with one WARNING and one CRITICAL comparison."""
    return _FakeRegressionService(
        {
            "cmp-1": make_regression_result(
                baseline_run_id="run-a", candidate_run_id="run-b", overall_severity="WARNING"
            ),
            "cmp-2": make_regression_result(
                baseline_run_id="run-c", candidate_run_id="run-d", overall_severity="CRITICAL"
            ),
        }
    )


def _override(app: FastAPI, service: RegressionService) -> None:
    app.dependency_overrides[get_regression_service] = lambda: service


def test_list_regressions_returns_all_by_default(
    app: FastAPI, client: TestClient, fake_regression_service: _FakeRegressionService
) -> None:
    """GET /regressions lists every persisted comparison."""
    _override(app, fake_regression_service)
    response = client.get("/api/v1/regressions")
    assert response.status_code == 200
    assert response.json()["total"] == 2


def test_list_regressions_filters_by_severity(
    app: FastAPI, client: TestClient, fake_regression_service: _FakeRegressionService
) -> None:
    """GET /regressions?severity=CRITICAL returns only matching comparisons."""
    _override(app, fake_regression_service)
    response = client.get("/api/v1/regressions", params={"severity": "CRITICAL"})
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["comparison_id"] == "cmp-2"


def test_get_regression_returns_detail_with_metric_deltas(
    app: FastAPI, client: TestClient, fake_regression_service: _FakeRegressionService
) -> None:
    """GET /regressions/{comparison_id} returns the full comparison detail."""
    _override(app, fake_regression_service)
    response = client.get("/api/v1/regressions/cmp-1")
    assert response.status_code == 200
    body = response.json()
    assert body["comparison_id"] == "cmp-1"
    assert body["baseline_run_id"] == "run-a"
    assert "new_failures" in body


def test_get_regression_404_when_missing(
    app: FastAPI, client: TestClient, fake_regression_service: _FakeRegressionService
) -> None:
    """GET /regressions/{comparison_id} 404s for an unknown id."""
    _override(app, fake_regression_service)
    response = client.get("/api/v1/regressions/does-not-exist")
    assert response.status_code == 404
