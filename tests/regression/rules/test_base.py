"""Tests for ThresholdMetricRule: shared threshold-comparison logic.

`ThresholdMetricRule` is designed to be subclassed (each concrete rule sets
`name` as a class attribute) — these tests exercise it through a minimal
test subclass, exactly like the five real rules do.
"""

from __future__ import annotations

import pytest

from veris.regression.results import MetricDelta, RunComparison
from veris.regression.rules.base import ThresholdMetricRule


class _TestRule(ThresholdMetricRule):
    """A minimal concrete rule for exercising the shared base's logic."""

    name = "test_rule"


def _comparison(**metric_deltas: MetricDelta) -> RunComparison:
    return RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        metric_deltas=metric_deltas,
        overall_regression_score=0.0,
    )


def test_constructor_rejects_negative_thresholds() -> None:
    """Negative thresholds are rejected."""
    with pytest.raises(ValueError, match="negative"):
        _TestRule(
            metric_name="accuracy",
            direction="decrease_is_bad",
            warning_threshold=-0.1,
            critical_threshold=0.2,
        )


def test_constructor_rejects_critical_below_warning() -> None:
    """critical_threshold below warning_threshold is rejected."""
    with pytest.raises(ValueError, match="critical_threshold"):
        _TestRule(
            metric_name="accuracy",
            direction="decrease_is_bad",
            warning_threshold=0.2,
            critical_threshold=0.1,
        )


def test_missing_metric_passes() -> None:
    """A metric absent from the comparison passes with an explanatory message."""
    rule = _TestRule(
        metric_name="accuracy",
        direction="decrease_is_bad",
        warning_threshold=0.02,
        critical_threshold=0.05,
    )

    result = rule.evaluate(_comparison())

    assert result.severity == "PASS"
    assert result.passed is True
    assert "not present" in result.message


def test_decrease_is_bad_flags_a_drop() -> None:
    """direction='decrease_is_bad' flags a metric that went down."""
    rule = _TestRule(
        metric_name="accuracy",
        direction="decrease_is_bad",
        warning_threshold=0.02,
        critical_threshold=0.05,
    )
    comparison = _comparison(
        accuracy=MetricDelta(
            metric_name="accuracy", baseline_value=0.9, candidate_value=0.8, delta=-0.1
        )
    )

    result = rule.evaluate(comparison)

    assert result.severity == "CRITICAL"
    assert result.passed is False


def test_decrease_is_bad_ignores_an_increase() -> None:
    """direction='decrease_is_bad' does not flag a metric that went up."""
    rule = _TestRule(
        metric_name="accuracy",
        direction="decrease_is_bad",
        warning_threshold=0.02,
        critical_threshold=0.05,
    )
    comparison = _comparison(
        accuracy=MetricDelta(
            metric_name="accuracy", baseline_value=0.8, candidate_value=0.9, delta=0.1
        )
    )

    result = rule.evaluate(comparison)

    assert result.severity == "PASS"


def test_increase_is_bad_flags_an_increase() -> None:
    """direction='increase_is_bad' flags a metric that went up."""
    rule = _TestRule(
        metric_name="latency",
        direction="increase_is_bad",
        warning_threshold=100.0,
        critical_threshold=500.0,
    )
    comparison = _comparison(
        latency=MetricDelta(
            metric_name="latency", baseline_value=100.0, candidate_value=700.0, delta=600.0
        )
    )

    result = rule.evaluate(comparison)

    assert result.severity == "CRITICAL"


def test_warning_threshold_triggers_warning_not_critical() -> None:
    """A change between warning and critical thresholds triggers WARNING."""
    rule = _TestRule(
        metric_name="latency",
        direction="increase_is_bad",
        warning_threshold=100.0,
        critical_threshold=500.0,
    )
    comparison = _comparison(
        latency=MetricDelta(
            metric_name="latency", baseline_value=100.0, candidate_value=250.0, delta=150.0
        )
    )

    result = rule.evaluate(comparison)

    assert result.severity == "WARNING"
    assert result.passed is False


def test_change_below_warning_threshold_passes() -> None:
    """A change below the warning threshold passes cleanly."""
    rule = _TestRule(
        metric_name="latency",
        direction="increase_is_bad",
        warning_threshold=100.0,
        critical_threshold=500.0,
    )
    comparison = _comparison(
        latency=MetricDelta(
            metric_name="latency", baseline_value=100.0, candidate_value=110.0, delta=10.0
        )
    )

    result = rule.evaluate(comparison)

    assert result.severity == "PASS"
    assert result.passed is True


def test_result_details_include_raw_values() -> None:
    """The RuleResult details expose baseline/candidate/change for downstream reporting."""
    rule = _TestRule(
        metric_name="accuracy",
        direction="decrease_is_bad",
        warning_threshold=0.02,
        critical_threshold=0.05,
    )
    comparison = _comparison(
        accuracy=MetricDelta(
            metric_name="accuracy", baseline_value=0.9, candidate_value=0.8, delta=-0.1
        )
    )

    result = rule.evaluate(comparison)

    assert result.details["baseline_value"] == 0.9
    assert result.details["candidate_value"] == 0.8
    assert result.details["change"] == pytest.approx(-0.1)
