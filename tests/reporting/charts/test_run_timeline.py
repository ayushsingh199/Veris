"""Tests for `build_run_timeline_chart`."""

from __future__ import annotations

from tests.reporting.conftest import make_history
from veris.reporting.charts.run_timeline import build_run_timeline_chart


def test_run_timeline_chart_none_with_insufficient_data() -> None:
    """Fewer than two runs yields no chart."""
    assert build_run_timeline_chart([]) is None
    assert build_run_timeline_chart(make_history(1)) is None


def test_run_timeline_chart_built_with_enough_data() -> None:
    """Two or more runs produce a bar figure, one bar per run, colored by outcome."""
    history = make_history(3)
    fig = build_run_timeline_chart(history)
    assert fig is not None
    assert fig.data[0].type == "bar"
    assert len(fig.data[0].y) == 3
    # make_history alternates: index 0 is fully successful (green), index 1 has a failure (red).
    assert fig.data[0].marker.color[0] == "#2f9e44"
    assert fig.data[0].marker.color[1] == "#c92a2a"
