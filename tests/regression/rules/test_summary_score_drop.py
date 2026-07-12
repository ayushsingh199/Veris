"""Tests for SummaryScoreDropRule."""

from __future__ import annotations

from veris.regression.results import MetricDelta, RunComparison
from veris.regression.rules.summary_score_drop import SummaryScoreDropRule


def _comparison(baseline: float, candidate: float) -> RunComparison:
    return RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        metric_deltas={
            "summary_judge": MetricDelta(
                metric_name="summary_judge",
                baseline_value=baseline,
                candidate_value=candidate,
                delta=candidate - baseline,
            )
        },
        overall_regression_score=0.0,
    )


def test_registered_as_summary_score_drop() -> None:
    """The rule's name matches its registered key."""
    assert SummaryScoreDropRule().name == "summary_score_drop"


def test_default_thresholds_flag_a_large_drop_as_critical() -> None:
    """The default critical_threshold (0.15) flags a large summary score drop."""
    result = SummaryScoreDropRule().evaluate(_comparison(0.9, 0.7))

    assert result.severity == "CRITICAL"


def test_a_score_improvement_passes() -> None:
    """A summary score improvement never triggers this rule."""
    result = SummaryScoreDropRule().evaluate(_comparison(0.7, 0.9))

    assert result.severity == "PASS"
