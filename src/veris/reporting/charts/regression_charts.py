"""Regression charts: how comparison outcomes evolved across a task's comparison history."""

from __future__ import annotations

import logging
from collections import Counter

import plotly.graph_objects as go

from veris.regression.reports import RegressionSummary

_LOGGER = logging.getLogger(__name__)
_MIN_POINTS = 2
_SEVERITY_COLORS = {"PASS": "#2f9e44", "WARNING": "#e8590c", "CRITICAL": "#c92a2a"}


def build_regression_timeline_chart(
    comparison_history: list[RegressionSummary],
) -> go.Figure | None:
    """Build the regression-score-over-time chart.

    Args:
        comparison_history: Prior comparisons for the same task, oldest to newest.

    Returns:
        A line chart figure, or None if fewer than two comparisons exist.
    """
    if len(comparison_history) < _MIN_POINTS:
        _LOGGER.debug("Not enough comparisons for regression timeline chart")
        return None

    x_values = [summary.compared_at for summary in comparison_history]
    y_values = [summary.overall_regression_score for summary in comparison_history]
    colors = [
        _SEVERITY_COLORS.get(summary.overall_severity, "#868e96") for summary in comparison_history
    ]
    fig = go.Figure(
        go.Scatter(
            x=x_values,
            y=y_values,
            mode="lines+markers",
            marker={"color": colors, "size": 10},
        )
    )
    fig.update_layout(xaxis_title="Compared at", yaxis_title="Regression score", yaxis_range=[0, 1])
    _LOGGER.debug("Built regression timeline chart: comparisons=%d", len(comparison_history))
    return fig


def build_severity_distribution_chart(
    comparison_history: list[RegressionSummary],
) -> go.Figure | None:
    """Build the severity-outcome distribution chart.

    Args:
        comparison_history: Prior comparisons for the same task, oldest to newest.

    Returns:
        A pie chart figure, or None if no comparisons exist.
    """
    if not comparison_history:
        _LOGGER.debug("No comparisons available; skipping severity distribution chart")
        return None

    counts = Counter(summary.overall_severity for summary in comparison_history)
    labels = sorted(counts)
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=[counts[label] for label in labels],
            marker={"colors": [_SEVERITY_COLORS.get(label, "#868e96") for label in labels]},
        )
    )
    _LOGGER.debug("Built severity distribution chart: comparisons=%d", len(comparison_history))
    return fig
