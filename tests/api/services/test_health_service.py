"""Tests for `HealthService`."""

from __future__ import annotations

from veris.api.services.health_service import HealthService, ReadinessResult
from veris.storage.sqlite import SQLiteRunStore


def test_check_liveness_always_true() -> None:
    """check_liveness always reports True."""
    assert HealthService(run_store=None).check_liveness() is True


def test_check_readiness_without_a_store_is_treated_as_healthy() -> None:
    """A None run_store is reported as an intentionally disabled dependency, not a failure."""
    checks = HealthService(run_store=None).check_readiness()
    assert len(checks) == 1
    assert checks[0].healthy is True
    assert checks[0].detail == "persistence disabled"


def test_check_readiness_reports_healthy_when_store_responds(store: SQLiteRunStore) -> None:
    """A responsive RunStore is reported healthy."""
    checks = HealthService(run_store=store).check_readiness()
    assert checks == [ReadinessResult(name="run_store", healthy=True, detail=None)]


def test_check_readiness_reports_unhealthy_when_store_raises() -> None:
    """A RunStore that raises is reported unhealthy, with the error captured in detail."""

    class _BrokenStore:
        def list_runs(self, task_name: str | None = None) -> list[object]:
            raise RuntimeError("connection refused")

    checks = HealthService(run_store=_BrokenStore()).check_readiness()  # type: ignore[arg-type]
    assert checks[0].healthy is False
    assert checks[0].detail == "connection refused"
