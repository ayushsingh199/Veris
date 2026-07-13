"""Tests for the four metric trend charts and their shared helper."""

from __future__ import annotations

from tests.reporting.conftest import make_history
from veris.reporting.charts.trends import (
    build_accuracy_trend_chart,
    build_cost_trend_chart,
    build_latency_trend_chart,
    build_token_usage_chart,
)


def test_accuracy_trend_chart_none_with_insufficient_data() -> None:
    """Fewer than two runs with the metric yields no chart."""
    assert build_accuracy_trend_chart([]) is None
    assert build_accuracy_trend_chart(make_history(1)) is None


def test_accuracy_trend_chart_built_with_enough_data() -> None:
    """Two or more runs with the metric produce a scatter figure."""
    fig = build_accuracy_trend_chart(make_history(3, metric_name="accuracy"))
    assert fig is not None
    assert len(fig.data) == 1
    assert fig.data[0].type == "scatter"
    assert len(fig.data[0].y) == 3


def test_accuracy_trend_chart_skips_runs_missing_the_metric() -> None:
    """Runs that never computed 'accuracy' are excluded, not treated as zero."""
    history = make_history(3, metric_name="latency")
    assert build_accuracy_trend_chart(history) is None


def test_latency_cost_token_trend_charts_build_with_their_own_metric() -> None:
    """Each trend function reads its own metric key from RunMetadata.metric_values."""
    assert build_latency_trend_chart(make_history(3, metric_name="latency")) is not None
    assert build_cost_trend_chart(make_history(3, metric_name="cost")) is not None
    assert build_token_usage_chart(make_history(3, metric_name="token_usage")) is not None
