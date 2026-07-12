"""Tests for CostIncreaseRule."""

from __future__ import annotations

from veris.regression.results import MetricDelta, RunComparison
from veris.regression.rules.cost_increase import CostIncreaseRule


def _comparison(baseline: float, candidate: float) -> RunComparison:
    return RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        metric_deltas={
            "cost": MetricDelta(
                metric_name="cost",
                baseline_value=baseline,
                candidate_value=candidate,
                delta=candidate - baseline,
            )
        },
        overall_regression_score=0.0,
    )


def test_registered_as_cost_increase() -> None:
    """The rule's name matches its registered key."""
    assert CostIncreaseRule().name == "cost_increase"


def test_default_thresholds_flag_a_large_increase_as_critical() -> None:
    """The default critical_threshold ($0.05) flags a large cost increase."""
    result = CostIncreaseRule().evaluate(_comparison(0.01, 0.10))

    assert result.severity == "CRITICAL"


def test_a_cost_decrease_passes() -> None:
    """A cost decrease (cheaper candidate) never triggers this rule."""
    result = CostIncreaseRule().evaluate(_comparison(0.10, 0.01))

    assert result.severity == "PASS"


def test_custom_thresholds_are_respected() -> None:
    """Custom warning/critical thresholds override the defaults."""
    rule = CostIncreaseRule(warning_threshold=1.0, critical_threshold=2.0)

    result = rule.evaluate(_comparison(0.01, 0.10))

    assert result.severity == "PASS"
