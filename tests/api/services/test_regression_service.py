"""Tests for `RegressionService`, against a real in-memory `SQLiteRunStore`."""

from __future__ import annotations

import pytest

from tests.storage.conftest import make_regression_result
from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.services.regression_service import RegressionService
from veris.storage.exceptions import ComparisonNotFoundInStoreError
from veris.storage.sqlite import SQLiteRunStore


def test_list_regressions_raises_without_a_repository() -> None:
    """list_regressions raises ServiceUnavailableAPIError when unconfigured."""
    service = RegressionService(comparison_repository=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.list_regressions(task_name=None, severity=None, limit=10, offset=0)


def test_get_regression_raises_without_a_repository() -> None:
    """get_regression raises ServiceUnavailableAPIError when unconfigured."""
    service = RegressionService(comparison_repository=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.get_regression("cmp-1")


def test_list_and_get_regressions_round_trip(store: SQLiteRunStore) -> None:
    """A saved comparison can be listed and retrieved by its persisted id."""
    store.save_comparison(
        make_regression_result(
            baseline_run_id="a", candidate_run_id="b", overall_severity="WARNING"
        )
    )
    service = RegressionService(comparison_repository=store)

    page, total = service.list_regressions(task_name=None, severity=None, limit=50, offset=0)
    assert total == 1
    comparison_id, result = page[0]
    assert result.summary.overall_severity == "WARNING"
    assert service.get_regression(comparison_id).summary.baseline_run_id == "a"


def test_list_regressions_filters_by_severity(store: SQLiteRunStore) -> None:
    """severity filtering excludes comparisons that don't match."""
    store.save_comparison(
        make_regression_result(
            baseline_run_id="a", candidate_run_id="b", overall_severity="WARNING"
        )
    )
    store.save_comparison(
        make_regression_result(
            baseline_run_id="c", candidate_run_id="d", overall_severity="CRITICAL"
        )
    )
    service = RegressionService(comparison_repository=store)

    page, total = service.list_regressions(task_name=None, severity="CRITICAL", limit=50, offset=0)

    assert total == 1
    assert page[0][1].summary.overall_severity == "CRITICAL"


def test_get_regression_raises_for_unknown_id(store: SQLiteRunStore) -> None:
    """get_regression raises ComparisonNotFoundInStoreError for an unknown id."""
    service = RegressionService(comparison_repository=store)
    with pytest.raises(ComparisonNotFoundInStoreError):
        service.get_regression("does-not-exist")
