"""Tests for LatencyIncreaseRule."""

from __future__ import annotations

from veris.regression.results import MetricDelta, RunComparison
from veris.regression.rules.latency_increase import LatencyIncreaseRule


def _comparison(baseline: float, candidate: float) -> RunComparison:
    return RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        metric_deltas={
            "latency": MetricDelta(
                metric_name="latency",
                baseline_value=baseline,
                candidate_value=candidate,
                delta=candidate - baseline,
            )
        },
        overall_regression_score=0.0,
    )


def test_registered_as_latency_increase() -> None:
    """The rule's name matches its registered key."""
    assert LatencyIncreaseRule().name == "latency_increase"


def test_default_thresholds_flag_a_large_increase_as_critical() -> None:
    """The default critical_threshold (1000ms) flags a large latency spike."""
    result = LatencyIncreaseRule().evaluate(_comparison(100.0, 1200.0))

    assert result.severity == "CRITICAL"


def test_default_thresholds_warn_on_a_moderate_increase() -> None:
    """An increase between the default thresholds triggers WARNING."""
    result = LatencyIncreaseRule().evaluate(_comparison(100.0, 400.0))

    assert result.severity == "WARNING"


def test_a_latency_decrease_passes() -> None:
    """A latency decrease (faster candidate) never triggers this rule."""
    result = LatencyIncreaseRule().evaluate(_comparison(500.0, 100.0))

    assert result.severity == "PASS"
