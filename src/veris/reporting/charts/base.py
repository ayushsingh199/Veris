"""Shared chart infrastructure: figure -> embeddable HTML fragment conversion.

Every chart builder returns a `plotly.graph_objects.Figure | None` (`None`
when there isn't enough data to plot anything meaningful); `render_chart`
is the one place that knows how to turn a figure into the `RenderedChart`
view model templates embed — Plotly itself never appears in a template.
"""

from __future__ import annotations

import logging

import plotly.graph_objects as go

from veris.reporting.view_models.charts import RenderedChart

_LOGGER = logging.getLogger(__name__)

CHART_VERSIONS: dict[str, str] = {
    "accuracy_trend": "1.0",
    "latency_trend": "1.0",
    "cost_trend": "1.0",
    "token_usage_trend": "1.0",
    "category_accuracy": "1.0",
    "regression_timeline": "1.0",
    "severity_distribution": "1.0",
    "run_timeline": "1.0",
}

_HEIGHT = 360
_FONT_FAMILY = "-apple-system, Segoe UI, Roboto, Helvetica, Arial, sans-serif"


def render_chart(fig: go.Figure, *, name: str, title: str) -> RenderedChart:
    """Render a Plotly figure into an embeddable HTML fragment.

    Args:
        fig: The figure to render. Plotly.js itself is assumed to already
            be loaded once, globally, by the base report template.
        name: The chart's canonical registry name, e.g. `'accuracy_trend'`.
        title: The chart's human-readable title.

    Returns:
        The populated `RenderedChart`.

    Raises:
        KeyError: If `name` has no entry in `CHART_VERSIONS`.
    """
    # Deliberately set individual layout properties rather than a named
    # template (e.g. "plotly_white"): Plotly resolves a named template into
    # its full definition and embeds it in every figure's JSON, ballooning
    # each chart to several hundred KB for no visual benefit here.
    fig.update_layout(
        height=_HEIGHT,
        margin={"l": 40, "r": 20, "t": 20, "b": 40},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": _FONT_FAMILY, "size": 12, "color": "#1a1d23"},
    )
    html = fig.to_html(
        full_html=False,
        include_plotlyjs=False,
        config={"displaylogo": False, "responsive": True},
    )
    _LOGGER.debug("Rendered chart: name=%s", name)
    return RenderedChart(name=name, title=title, html=html, version=CHART_VERSIONS[name])
