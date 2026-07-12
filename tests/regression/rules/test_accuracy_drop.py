"""Tests for AccuracyDropRule."""

from __future__ import annotations

from veris.regression.results import MetricDelta, RunComparison
from veris.regression.rules.accuracy_drop import AccuracyDropRule


def _comparison(baseline: float, candidate: float) -> RunComparison:
    return RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        metric_deltas={
            "accuracy": MetricDelta(
                metric_name="accuracy",
                baseline_value=baseline,
                candidate_value=candidate,
                delta=candidate - baseline,
            )
        },
        overall_regression_score=0.0,
    )


def test_registered_as_accuracy_drop() -> None:
    """The rule's name matches its registered key."""
    assert AccuracyDropRule().name == "accuracy_drop"


def test_default_thresholds_flag_a_five_point_drop_as_critical() -> None:
    """The default critical_threshold (0.05) flags a 5-point accuracy drop."""
    result = AccuracyDropRule().evaluate(_comparison(0.90, 0.85))

    assert result.severity == "CRITICAL"


def test_default_thresholds_pass_a_one_point_drop() -> None:
    """A 1-point drop is below the default warning threshold (0.02) and passes."""
    result = AccuracyDropRule().evaluate(_comparison(0.90, 0.89))

    assert result.severity == "PASS"


def test_custom_thresholds_are_respected() -> None:
    """Custom warning/critical thresholds override the defaults."""
    rule = AccuracyDropRule(warning_threshold=0.5, critical_threshold=0.9)

    result = rule.evaluate(_comparison(0.90, 0.85))

    assert result.severity == "PASS"
