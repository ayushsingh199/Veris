"""Chart builders: Plotly figures generated independently of any template.

Each function returns a `plotly.graph_objects.Figure | None`; `build_chart_section`
(via `builder.py`) runs all of them and collects the ones with enough data.
"""

from __future__ import annotations

from veris.reporting.charts.base import CHART_VERSIONS, render_chart
from veris.reporting.charts.builder import build_chart_section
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

__all__ = [
    "CHART_VERSIONS",
    "build_accuracy_trend_chart",
    "build_category_accuracy_chart",
    "build_chart_section",
    "build_cost_trend_chart",
    "build_latency_trend_chart",
    "build_regression_timeline_chart",
    "build_run_timeline_chart",
    "build_severity_distribution_chart",
    "build_token_usage_chart",
    "render_chart",
]
