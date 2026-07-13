"""Run timeline chart: run duration over time, colored by outcome."""

from __future__ import annotations

import logging

import plotly.graph_objects as go

from veris.regression.models import RunMetadata

_LOGGER = logging.getLogger(__name__)
_MIN_POINTS = 2
_SUCCESS_COLOR = "#2f9e44"
_FAILURE_COLOR = "#c92a2a"


def build_run_timeline_chart(history: list[RunMetadata]) -> go.Figure | None:
    """Build the run-duration-over-time chart.

    Args:
        history: Prior runs for the same task, oldest to newest.

    Returns:
        A bar chart figure, or None if fewer than two runs exist.
    """
    if len(history) < _MIN_POINTS:
        _LOGGER.debug("Not enough runs for run timeline chart")
        return None

    x_values = [run.started_at for run in history]
    durations = [(run.completed_at - run.started_at).total_seconds() for run in history]
    colors = [_SUCCESS_COLOR if run.is_fully_successful else _FAILURE_COLOR for run in history]
    fig = go.Figure(
        go.Bar(
            x=x_values, y=durations, marker={"color": colors}, text=[run.run_id for run in history]
        )
    )
    fig.update_layout(xaxis_title="Run started at", yaxis_title="Duration (s)")
    _LOGGER.debug("Built run timeline chart: runs=%d", len(history))
    return fig
