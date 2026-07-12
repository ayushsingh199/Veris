"""Tests for `_ComparisonStore`: comparison persistence and severity/date queries."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from tests.storage.conftest import make_regression_result
from veris.storage.exceptions import ComparisonNotFoundInStoreError
from veris.storage.sqlite import SQLiteRunStore


def test_save_and_get_comparison_round_trips(store: SQLiteRunStore) -> None:
    """save_comparison then get_comparison reconstructs an equivalent RegressionResult."""
    result = make_regression_result(
        baseline_run_id="run-a", candidate_run_id="run-b", overall_severity="WARNING"
    )
    manifest = store.save_comparison(result)

    loaded = store.get_comparison(manifest.comparison_id)
    assert loaded.summary.overall_severity == "WARNING"
    assert loaded.comparison.baseline_run_id == "run-a"
    assert loaded.comparison.candidate_run_id == "run-b"
    assert loaded.rule_results[0].rule_name == "accuracy_drop"


def test_get_comparison_raises_for_missing_id(store: SQLiteRunStore) -> None:
    """get_comparison raises ComparisonNotFoundInStoreError for an unknown id."""
    with pytest.raises(ComparisonNotFoundInStoreError):
        store.get_comparison("does-not-exist")


def test_list_comparisons_filters_by_task(store: SQLiteRunStore) -> None:
    """list_comparisons(task_name=...) only returns matching comparison ids."""
    store.save_comparison(
        make_regression_result(
            baseline_run_id="a", candidate_run_id="b", task_name="email_classification"
        )
    )
    store.save_comparison(
        make_regression_result(
            baseline_run_id="c", candidate_run_id="d", task_name="sql_generation"
        )
    )

    assert len(store.list_comparisons("sql_generation")) == 1
    assert len(store.list_comparisons()) == 2


def test_query_comparisons_filters_by_severity(store: SQLiteRunStore) -> None:
    """query_comparisons(severity=...) only returns matching comparison ids."""
    store.save_comparison(
        make_regression_result(baseline_run_id="a", candidate_run_id="b", overall_severity="PASS")
    )
    store.save_comparison(
        make_regression_result(
            baseline_run_id="c", candidate_run_id="d", overall_severity="CRITICAL"
        )
    )

    critical_ids = store.query_comparisons(severity="CRITICAL")
    assert len(critical_ids) == 1
    result = store.get_comparison(critical_ids[0])
    assert result.summary.overall_severity == "CRITICAL"


def test_query_comparisons_filters_by_date_range(store: SQLiteRunStore) -> None:
    """query_comparisons honors compared_after/compared_before bounds."""
    result = make_regression_result(baseline_run_id="a", candidate_run_id="b")
    store.save_comparison(result)

    future_only = store.query_comparisons(compared_after=datetime(2099, 1, 1, tzinfo=UTC))
    assert future_only == []

    past_and_now = store.query_comparisons(compared_before=datetime(2099, 1, 1, tzinfo=UTC))
    assert len(past_and_now) == 1
