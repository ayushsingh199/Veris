"""Tests for TokenSpikeRule."""

from __future__ import annotations

from veris.regression.results import MetricDelta, RunComparison
from veris.regression.rules.token_spike import TokenSpikeRule


def _comparison(baseline: float, candidate: float) -> RunComparison:
    return RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        metric_deltas={
            "token_usage": MetricDelta(
                metric_name="token_usage",
                baseline_value=baseline,
                candidate_value=candidate,
                delta=candidate - baseline,
            )
        },
        overall_regression_score=0.0,
    )


def test_registered_as_token_spike() -> None:
    """The rule's name matches its registered key."""
    assert TokenSpikeRule().name == "token_spike"


def test_default_thresholds_flag_a_large_spike_as_critical() -> None:
    """The default critical_threshold (5000 tokens) flags a large token spike."""
    result = TokenSpikeRule().evaluate(_comparison(1000.0, 8000.0))

    assert result.severity == "CRITICAL"


def test_a_token_decrease_passes() -> None:
    """A token usage decrease never triggers this rule."""
    result = TokenSpikeRule().evaluate(_comparison(8000.0, 1000.0))

    assert result.severity == "PASS"
