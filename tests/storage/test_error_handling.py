"""Tests for the defensive `except SQLAlchemyError -> StorageError` branches.

Every store method wraps unexpected SQLAlchemy failures in `StorageError`
rather than leaking a database-specific exception type. These are hard to
trigger with a genuinely broken query against a healthy in-memory SQLite
database, so each test patches the specific `Session` method involved to
simulate a real driver-level failure.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from tests.storage.conftest import make_regression_result, make_result, make_summary
from veris.storage.exceptions import StorageError
from veris.storage.sqlite import SQLiteRunStore


def test_save_run_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """save_run wraps a Session.get failure in StorageError."""
    with (
        patch.object(Session, "get", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.save_run(make_result("run-1"))


def test_save_summary_only_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """save_summary_only wraps a Session.get failure in StorageError."""
    with (
        patch.object(Session, "get", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.save_summary_only(make_summary("run-1"))


def test_tag_run_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """tag_run wraps a Session.get failure in StorageError."""
    store.save_run(make_result("run-1"))
    with (
        patch.object(Session, "get", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.tag_run("run-1", "baseline")


def test_delete_run_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """delete_run wraps a Session.get failure in StorageError."""
    store.save_run(make_result("run-1"))
    with (
        patch.object(Session, "get", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.delete_run("run-1")


def test_get_run_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """get_run (via _RunReader._get_or_raise) wraps a Session.get failure in StorageError."""
    store.save_run(make_result("run-1"))
    with (
        patch.object(Session, "get", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.get_run("run-1")


def test_query_runs_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """query_runs wraps a Session.execute failure in StorageError."""
    with (
        patch.object(Session, "execute", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.query_runs()


def test_save_comparison_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """save_comparison wraps a Session.add failure in StorageError."""
    result = make_regression_result(baseline_run_id="a", candidate_run_id="b")
    with (
        patch.object(Session, "add", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.save_comparison(result)


def test_get_comparison_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """get_comparison wraps a Session.get failure in StorageError."""
    manifest = store.save_comparison(
        make_regression_result(baseline_run_id="a", candidate_run_id="b")
    )
    with (
        patch.object(Session, "get", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.get_comparison(manifest.comparison_id)


def test_query_comparisons_wraps_unexpected_errors(store: SQLiteRunStore) -> None:
    """query_comparisons wraps a Session.execute failure in StorageError."""
    with (
        patch.object(Session, "execute", side_effect=SQLAlchemyError("boom")),
        pytest.raises(StorageError),
    ):
        store.query_comparisons()
