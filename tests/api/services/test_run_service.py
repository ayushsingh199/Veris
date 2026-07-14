"""Tests for `RunService`, against a real in-memory `SQLiteRunStore`."""

from __future__ import annotations

import pytest

from tests.storage.conftest import make_result
from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.services.run_service import RunService
from veris.storage.exceptions import RunNotFoundInStoreError
from veris.storage.sqlite import SQLiteRunStore


def test_list_runs_raises_when_no_store_configured() -> None:
    """list_runs raises ServiceUnavailableAPIError when no RunStore is configured."""
    service = RunService(run_store=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.list_runs(task_name=None, limit=10, offset=0)


def test_get_run_raises_when_no_store_configured() -> None:
    """get_run raises ServiceUnavailableAPIError when no RunStore is configured."""
    service = RunService(run_store=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.get_run("run-1")


def test_delete_run_raises_when_no_store_configured() -> None:
    """delete_run raises ServiceUnavailableAPIError when no RunStore is configured."""
    service = RunService(run_store=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.delete_run("run-1")


def test_get_predictions_raises_when_no_store_configured() -> None:
    """get_predictions raises ServiceUnavailableAPIError when no RunStore is configured."""
    service = RunService(run_store=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.get_predictions("run-1")


def test_list_runs_paginates_in_memory(store: SQLiteRunStore) -> None:
    """list_runs slices the matching runs by limit/offset and reports the true total."""
    for i in range(5):
        store.save_run(make_result(f"run-{i}"))
    service = RunService(run_store=store)

    page, total = service.list_runs(task_name=None, limit=2, offset=1)

    assert total == 5
    assert len(page) == 2


def test_list_runs_filters_by_task_name(store: SQLiteRunStore) -> None:
    """list_runs only returns runs for the requested task."""
    store.save_run(make_result("run-a"))
    service = RunService(run_store=store)

    page, total = service.list_runs(task_name="nonexistent_task", limit=50, offset=0)

    assert total == 0
    assert page == []


def test_get_run_returns_metadata(store: SQLiteRunStore) -> None:
    """get_run returns the persisted run's metadata."""
    store.save_run(make_result("run-a"))
    service = RunService(run_store=store)

    metadata = service.get_run("run-a")

    assert metadata.run_id == "run-a"


def test_get_run_raises_for_unknown_id(store: SQLiteRunStore) -> None:
    """get_run raises RunNotFoundInStoreError for an unknown run id."""
    service = RunService(run_store=store)
    with pytest.raises(RunNotFoundInStoreError):
        service.get_run("does-not-exist")


def test_delete_run_removes_the_run(store: SQLiteRunStore) -> None:
    """delete_run removes the run so a subsequent get_run fails."""
    store.save_run(make_result("run-a"))
    service = RunService(run_store=store)

    service.delete_run("run-a")

    with pytest.raises(RunNotFoundInStoreError):
        service.get_run("run-a")


def test_get_predictions_returns_the_runs_prediction_records(store: SQLiteRunStore) -> None:
    """get_predictions returns every prediction persisted with the run."""
    store.save_run(make_result("run-a"))
    service = RunService(run_store=store)

    predictions = service.get_predictions("run-a")

    assert {prediction.record_id for prediction in predictions} == {"rec-1", "rec-2"}


def test_get_predictions_raises_for_unknown_id(store: SQLiteRunStore) -> None:
    """get_predictions raises RunNotFoundInStoreError for an unknown run id."""
    service = RunService(run_store=store)
    with pytest.raises(RunNotFoundInStoreError):
        service.get_predictions("does-not-exist")
