"""Tests for `RegressionAlertPolicy`."""

from __future__ import annotations

import pytest

from tests.notifications.conftest import make_run_metadata
from tests.storage.conftest import make_regression_result
from veris.notifications.policies.base import AlertContext
from veris.notifications.policies.regression import RegressionAlertPolicy


def test_rejects_invalid_score_threshold() -> None:
    """score_threshold must be within [0.0, 1.0]."""
    with pytest.raises(ValueError, match=r"\[0\.0, 1\.0\]"):
        RegressionAlertPolicy(score_threshold=1.5)


def test_passes_without_regression_data() -> None:
    """No regression comparison in context yields should_alert=False."""
    policy = RegressionAlertPolicy()
    context = AlertContext(run_metadata=make_run_metadata())
    decision = policy.evaluate(context)
    assert decision.should_alert is False
    assert decision.severity == "PASS"


def test_alerts_when_score_meets_threshold() -> None:
    """A regression score at or above the threshold triggers an alert."""
    regression = make_regression_result(baseline_run_id="a", candidate_run_id="b")
    comparison = regression.comparison.model_copy(update={"overall_regression_score": 0.2})
    regression = regression.model_copy(update={"comparison": comparison})

    policy = RegressionAlertPolicy(score_threshold=0.1)
    context = AlertContext(run_metadata=make_run_metadata(), regression=regression)
    decision = policy.evaluate(context)

    assert decision.should_alert is True
    assert decision.severity == "WARNING"
    assert decision.details["regression_score"] == 0.2


def test_alerts_on_any_new_failure_regardless_of_score() -> None:
    """Even a zero regression score alerts if new_failures is non-empty."""
    regression = make_regression_result(baseline_run_id="a", candidate_run_id="b")
    comparison = regression.comparison.model_copy(
        update={"overall_regression_score": 0.0, "new_failures": ["rec-1"]}
    )
    regression = regression.model_copy(update={"comparison": comparison})

    policy = RegressionAlertPolicy(score_threshold=0.5)
    context = AlertContext(run_metadata=make_run_metadata(), regression=regression)
    decision = policy.evaluate(context)

    assert decision.should_alert is True
    assert decision.details["new_failures"] == 1


def test_does_not_alert_below_threshold_with_no_new_failures() -> None:
    """Below threshold with zero new failures does not alert."""
    regression = make_regression_result(baseline_run_id="a", candidate_run_id="b")
    comparison = regression.comparison.model_copy(
        update={"overall_regression_score": 0.01, "new_failures": []}
    )
    regression = regression.model_copy(update={"comparison": comparison})

    policy = RegressionAlertPolicy(score_threshold=0.05)
    context = AlertContext(run_metadata=make_run_metadata(), regression=regression)
    decision = policy.evaluate(context)

    assert decision.should_alert is False
