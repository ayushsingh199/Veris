"""Tests for `build_category_accuracy_chart`."""

from __future__ import annotations

from tests.reporting.conftest import make_result, make_summary
from veris.evaluation.results import MetricResult
from veris.reporting.charts.category_accuracy import build_category_accuracy_chart


def test_category_accuracy_chart_none_without_metric() -> None:
    """A run that never computed category_accuracy yields no chart."""
    result = make_result("run-1")
    assert build_category_accuracy_chart(result) is None


def test_category_accuracy_chart_none_with_empty_breakdown() -> None:
    """A category_accuracy metric with no per_category breakdown yields no chart."""
    result = make_result(
        "run-1",
        summary=make_summary(
            "run-1",
            metrics=[
                MetricResult(
                    metric_name="category_accuracy", value=0.0, details={"evaluable_count": 0}
                )
            ],
        ),
    )
    assert build_category_accuracy_chart(result) is None


def test_category_accuracy_chart_built_from_per_category_breakdown() -> None:
    """A populated per_category breakdown produces one bar per category."""
    result = make_result(
        "run-1",
        summary=make_summary(
            "run-1",
            metrics=[
                MetricResult(
                    metric_name="category_accuracy",
                    value=0.75,
                    details={
                        "per_category": {
                            "billing": {"correct": 3, "total": 4},
                            "technical": {"correct": 1, "total": 2},
                        }
                    },
                )
            ],
        ),
    )
    fig = build_category_accuracy_chart(result)
    assert fig is not None
    assert list(fig.data[0].x) == ["billing", "technical"]
    assert list(fig.data[0].y) == [0.75, 0.5]
