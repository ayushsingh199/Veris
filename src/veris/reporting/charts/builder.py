"""`build_chart_section`: runs every chart builder and collects what rendered.

Charts with insufficient data return `None` and are silently omitted —
missing history or a first-ever run should never break report generation.
"""

from __future__ import annotations

import logging

import plotly.graph_objects as go

from veris.reporting.charts.base import render_chart
from veris.reporting.charts.category_accuracy import build_category_accuracy_chart
from veris.reporting.charts.regression_charts import (
    build_regression_timeline_chart,
    build_severity_distribution_chart,
)
from veris.reporting.charts.run_timeline import build_run_timeline_chart
from veris.reporting.charts.trends import (
    build_accuracy_trend_chart,
    build_cost_trend_chart,
    build_latency_trend_chart,
    build_token_usage_chart,
)
from veris.reporting.models import ReportRequest
from veris.reporting.view_models.charts import ChartSection, RenderedChart

_LOGGER = logging.getLogger(__name__)


def build_chart_section(request: ReportRequest) -> ChartSection:
    """Build every chart this report has enough data for.

    Args:
        request: The report request, providing run history and comparison
            history for the trend/timeline/distribution charts.

    Returns:
        A `ChartSection` containing every chart that had enough data to render.
    """
    candidates: list[tuple[str, str, go.Figure | None]] = [
        ("accuracy_trend", "Accuracy Trend", build_accuracy_trend_chart(request.history)),
        ("latency_trend", "Latency Trend", build_latency_trend_chart(request.history)),
        ("cost_trend", "Cost Trend", build_cost_trend_chart(request.history)),
        ("token_usage_trend", "Token Usage Trend", build_token_usage_chart(request.history)),
        ("category_accuracy", "Category Accuracy", build_category_accuracy_chart(request.result)),
        (
            "regression_timeline",
            "Regression Timeline",
            build_regression_timeline_chart(request.comparison_history),
        ),
        (
            "severity_distribution",
            "Severity Distribution",
            build_severity_distribution_chart(request.comparison_history),
        ),
        ("run_timeline", "Run Timeline", build_run_timeline_chart(request.history)),
    ]
    charts: dict[str, RenderedChart] = {
        name: render_chart(fig, name=name, title=title)
        for name, title, fig in candidates
        if fig is not None
    }
    _LOGGER.info(
        "Built chart section: run_id=%s charts=%d/%d",
        request.result.run_id,
        len(charts),
        len(candidates),
    )
    return ChartSection(charts=charts)
