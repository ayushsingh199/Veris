"""Tests for `build_regression_timeline_chart` and `build_severity_distribution_chart`."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from veris.regression.reports import RegressionSummary
from veris.reporting.charts.regression_charts import (
    build_regression_timeline_chart,
    build_severity_distribution_chart,
)


def _summary(severity: str, days_ago: int) -> RegressionSummary:
    now = datetime.now(UTC)
    return RegressionSummary(
        baseline_run_id="run-a",
        candidate_run_id="run-b",
        task_name="email_classification",
        overall_severity=severity,
        rules_passed=1,
        rules_failed=0,
        overall_regression_score=0.1,
        compared_at=now - timedelta(days=days_ago),
    )


def test_regression_timeline_chart_none_with_insufficient_data() -> None:
    """Fewer than two comparisons yields no timeline chart."""
    assert build_regression_timeline_chart([]) is None
    assert build_regression_timeline_chart([_summary("PASS", 1)]) is None


def test_regression_timeline_chart_built_with_enough_data() -> None:
    """Two or more comparisons produce a scatter figure with one point each."""
    history = [_summary("PASS", 2), _summary("WARNING", 1)]
    fig = build_regression_timeline_chart(history)
    assert fig is not None
    assert len(fig.data[0].y) == 2


def test_severity_distribution_chart_none_without_comparisons() -> None:
    """No comparisons yields no distribution chart."""
    assert build_severity_distribution_chart([]) is None


def test_severity_distribution_chart_counts_by_severity() -> None:
    """The pie chart's values match the count of each severity."""
    history = [_summary("PASS", 3), _summary("PASS", 2), _summary("CRITICAL", 1)]
    fig = build_severity_distribution_chart(history)
    assert fig is not None
    labels = list(fig.data[0].labels)
    values = dict(zip(labels, fig.data[0].values, strict=True))
    assert values["PASS"] == 2
    assert values["CRITICAL"] == 1
