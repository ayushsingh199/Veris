"""Trend charts: accuracy, latency, cost, and token usage over a task's run history.

All four are the same shape — one metric's value plotted against
`started_at` across `RunMetadata` history — so they share one generic
line-chart builder and differ only in which metric and axis label to use.
"""

from __future__ import annotations

import logging

import plotly.graph_objects as go

from veris.regression.models import RunMetadata

_LOGGER = logging.getLogger(__name__)
_MIN_POINTS = 2


def build_accuracy_trend_chart(history: list[RunMetadata]) -> go.Figure | None:
    """Build the accuracy-over-time trend chart.

    Args:
        history: Prior runs for the same task, oldest to newest.

    Returns:
        A line chart figure, or None if fewer than two runs have an
        `accuracy` metric.
    """
    return _build_trend_chart(history, metric_name="accuracy", y_title="Accuracy")


def build_latency_trend_chart(history: list[RunMetadata]) -> go.Figure | None:
    """Build the average-latency-over-time trend chart.

    Args:
        history: Prior runs for the same task, oldest to newest.

    Returns:
        A line chart figure, or None if fewer than two runs have a
        `latency` metric.
    """
    return _build_trend_chart(history, metric_name="latency", y_title="Latency (ms)")


def build_cost_trend_chart(history: list[RunMetadata]) -> go.Figure | None:
    """Build the total-cost-over-time trend chart.

    Args:
        history: Prior runs for the same task, oldest to newest.

    Returns:
        A line chart figure, or None if fewer than two runs have a
        `cost` metric.
    """
    return _build_trend_chart(history, metric_name="cost", y_title="Cost (USD)")


def build_token_usage_chart(history: list[RunMetadata]) -> go.Figure | None:
    """Build the total-token-usage-over-time trend chart.

    Args:
        history: Prior runs for the same task, oldest to newest.

    Returns:
        A line chart figure, or None if fewer than two runs have a
        `token_usage` metric.
    """
    return _build_trend_chart(history, metric_name="token_usage", y_title="Total tokens")


def _build_trend_chart(
    history: list[RunMetadata], *, metric_name: str, y_title: str
) -> go.Figure | None:
    """Build a generic metric-over-time line chart from run history.

    Args:
        history: Prior runs for the same task, oldest to newest.
        metric_name: The `RunMetadata.metric_values` key to plot.
        y_title: The y-axis label.

    Returns:
        A line chart figure, or None if fewer than `_MIN_POINTS` runs
        report a value for `metric_name`.
    """
    points = [
        (run.started_at, run.metric_values[metric_name])
        for run in history
        if metric_name in run.metric_values
    ]
    if len(points) < _MIN_POINTS:
        _LOGGER.debug("Not enough data points for %s trend chart: %d", metric_name, len(points))
        return None

    x_values, y_values = zip(*points, strict=True)
    fig = go.Figure(go.Scatter(x=list(x_values), y=list(y_values), mode="lines+markers"))
    fig.update_layout(xaxis_title="Run started at", yaxis_title=y_title)
    _LOGGER.debug("Built %s trend chart: points=%d", metric_name, len(points))
    return fig
