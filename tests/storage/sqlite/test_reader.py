"""Tests for `_RunReader`: single-run loads (run, summary, artifacts, metadata)."""

from __future__ import annotations

import pytest

from tests.storage.conftest import make_result, make_summary
from veris.storage.exceptions import RunNotFoundInStoreError, StorageError
from veris.storage.sqlite import SQLiteRunStore


def test_get_run_reconstructs_full_result(store: SQLiteRunStore) -> None:
    """get_run reconstructs task, predictions, summary, and log lines."""
    result = make_result("run-1")
    store.save_run(result)

    loaded = store.get_run("run-1")
    assert loaded.task == result.task
    assert [p.record_id for p in loaded.predictions] == ["rec-1", "rec-2"]
    assert loaded.summary.total_records == 2
    assert loaded.log_lines == ["starting", "done"]


def test_get_run_raises_for_missing_run(store: SQLiteRunStore) -> None:
    """get_run raises RunNotFoundInStoreError for an unknown id."""
    with pytest.raises(RunNotFoundInStoreError):
        store.get_run("missing")


def test_get_run_raises_storage_error_for_summary_only_run(store: SQLiteRunStore) -> None:
    """get_run on a summary-only save (no task) raises StorageError, not a crash."""
    store.save_summary_only(make_summary("run-summary-only"))
    with pytest.raises(StorageError):
        store.get_run("run-summary-only")


def test_get_summary_returns_metrics_without_predictions(store: SQLiteRunStore) -> None:
    """get_summary works even for a summary-only save."""
    store.save_summary_only(make_summary("run-1", total_records=3))
    summary = store.get_summary("run-1")
    assert summary.total_records == 3
    assert summary.metrics[0].value == 0.9


def test_get_summary_raises_for_missing_run(store: SQLiteRunStore) -> None:
    """get_summary raises RunNotFoundInStoreError for an unknown id."""
    with pytest.raises(RunNotFoundInStoreError):
        store.get_summary("missing")


def test_get_artifact_manifest_reflects_saved_files(store: SQLiteRunStore) -> None:
    """get_artifact_manifest returns a manifest describing the persisted logical files."""
    store.save_run(make_result("run-1"))
    manifest = store.get_artifact_manifest("run-1")
    assert manifest.run_id == "run-1"
    assert "predictions" in manifest.files


def test_get_artifact_manifest_raises_for_missing_run(store: SQLiteRunStore) -> None:
    """get_artifact_manifest raises RunNotFoundInStoreError for an unknown id."""
    with pytest.raises(RunNotFoundInStoreError):
        store.get_artifact_manifest("missing")


def test_get_run_metadata_includes_tags(store: SQLiteRunStore) -> None:
    """get_run_metadata reports the run's currently assigned tags, sorted."""
    store.save_run(make_result("run-1"), tags=["zeta", "alpha"])
    metadata = store.get_run_metadata("run-1")
    assert metadata.labels == ["alpha", "zeta"]
    assert metadata.metric_values == {"accuracy": 0.9}


def test_get_run_metadata_raises_for_missing_run(store: SQLiteRunStore) -> None:
    """get_run_metadata raises RunNotFoundInStoreError for an unknown id."""
    with pytest.raises(RunNotFoundInStoreError):
        store.get_run_metadata("missing")
