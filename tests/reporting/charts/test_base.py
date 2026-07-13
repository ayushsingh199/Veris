"""Tests for `render_chart` and `CHART_VERSIONS`."""

from __future__ import annotations

import plotly.graph_objects as go
import pytest

from veris.reporting.charts.base import CHART_VERSIONS, render_chart


def test_render_chart_produces_embeddable_fragment_without_full_html() -> None:
    """render_chart returns a div+script fragment, not a full <html> document."""
    fig = go.Figure(go.Scatter(x=[1, 2], y=[1, 2]))
    chart = render_chart(fig, name="accuracy_trend", title="Accuracy Trend")

    assert chart.name == "accuracy_trend"
    assert chart.title == "Accuracy Trend"
    assert chart.version == CHART_VERSIONS["accuracy_trend"]
    assert "<html" not in chart.html
    assert "Plotly.newPlot" in chart.html
    assert "plotly-graph-div" in chart.html


def test_render_chart_excludes_plotlyjs_bundle() -> None:
    """render_chart never embeds the Plotly.js library itself (that's done once, globally)."""
    fig = go.Figure(go.Bar(x=["a"], y=[1]))
    chart = render_chart(fig, name="category_accuracy", title="Category Accuracy")
    assert "Plotly.min.js" not in chart.html
    # The full plotly.js source defines Plotly.newPlot's implementation; a
    # fragment excluding the bundle is far smaller than the ~4MB library.
    assert len(chart.html) < 50_000


def test_render_chart_raises_for_unregistered_chart_name() -> None:
    """An unknown chart name has no entry in CHART_VERSIONS and raises KeyError."""
    fig = go.Figure(go.Scatter(x=[1], y=[1]))
    with pytest.raises(KeyError):
        render_chart(fig, name="not_a_real_chart", title="Nope")
