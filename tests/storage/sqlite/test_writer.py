"""Tests for `_RunWriter`: transactions, rollback, tagging, deletion."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from tests.storage.conftest import make_result, make_summary
from veris.storage.exceptions import DuplicateRunError, RunNotFoundInStoreError
from veris.storage.sqlite import SQLiteRunStore


def test_save_run_persists_full_result(store: SQLiteRunStore) -> None:
    """save_run persists a full result, retrievable via get_run."""
    result = make_result("run-1")
    metadata = store.save_run(result)

    assert metadata.run_id == "run-1"
    assert metadata.model == "gpt-4o-mini"
    loaded = store.get_run("run-1")
    assert loaded.run_id == "run-1"
    assert len(loaded.predictions) == 2
    assert loaded.task.task_name == "email_classification"


def test_save_run_persists_tags(store: SQLiteRunStore) -> None:
    """Tags passed to save_run are persisted in the same transaction."""
    result = make_result("run-1")
    metadata = store.save_run(result, tags=["baseline", "production"])

    assert metadata.labels == ["baseline", "production"]
    assert store.get_run_metadata("run-1").labels == ["baseline", "production"]


def test_save_run_rejects_duplicate_run_id(store: SQLiteRunStore) -> None:
    """Saving the same run_id twice raises DuplicateRunError."""
    result = make_result("run-1")
    store.save_run(result)

    with pytest.raises(DuplicateRunError):
        store.save_run(result)


def test_save_run_rolls_back_on_failure(store: SQLiteRunStore) -> None:
    """If persistence fails partway through, no run row is left behind."""
    result = make_result("run-fail")
    with (
        patch("veris.storage.sqlite.writer.build_run_row", side_effect=RuntimeError("boom")),
        pytest.raises(RuntimeError, match="boom"),
    ):
        store.save_run(result)

    assert store.list_runs() == []
    with pytest.raises(RunNotFoundInStoreError):
        store.get_run("run-fail")


def test_save_summary_only_inserts_new_run(store: SQLiteRunStore) -> None:
    """save_summary_only persists a bare summary without task/predictions."""
    summary = make_summary("run-summary")
    store.save_summary_only(summary)

    loaded = store.get_summary("run-summary")
    assert loaded.run_id == "run-summary"
    assert loaded.metrics[0].metric_name == "accuracy"


def test_save_summary_only_updates_existing_run(store: SQLiteRunStore) -> None:
    """save_summary_only on an already-fully-saved run updates its summary fields in place."""
    result = make_result("run-both")
    store.save_run(result)

    updated_summary = make_summary("run-both", total_records=5, successful=4, failed=1)
    store.save_summary_only(updated_summary)

    loaded = store.get_summary("run-both")
    assert loaded.total_records == 5
    assert loaded.failed_predictions == 1
    # task/predictions from the original save_run are untouched
    full = store.get_run("run-both")
    assert len(full.predictions) == 2


def test_tag_run_is_idempotent(store: SQLiteRunStore) -> None:
    """Applying the same tag twice does not create a duplicate."""
    store.save_run(make_result("run-1"))
    store.tag_run("run-1", "baseline")
    store.tag_run("run-1", "baseline")

    assert store.get_run_metadata("run-1").labels == ["baseline"]


def test_tag_run_raises_for_missing_run(store: SQLiteRunStore) -> None:
    """Tagging a run that doesn't exist raises RunNotFoundInStoreError."""
    with pytest.raises(RunNotFoundInStoreError):
        store.tag_run("does-not-exist", "baseline")


def test_delete_run_removes_it(store: SQLiteRunStore) -> None:
    """delete_run removes the run; it's no longer retrievable."""
    store.save_run(make_result("run-1"))
    store.delete_run("run-1")

    assert store.list_runs() == []
    with pytest.raises(RunNotFoundInStoreError):
        store.get_run("run-1")


def test_delete_run_raises_for_missing_run(store: SQLiteRunStore) -> None:
    """Deleting a run that doesn't exist raises RunNotFoundInStoreError."""
    with pytest.raises(RunNotFoundInStoreError):
        store.delete_run("does-not-exist")
