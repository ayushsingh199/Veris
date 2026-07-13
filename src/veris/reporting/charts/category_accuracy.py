"""Category accuracy chart: per-category accuracy breakdown for the current run."""

from __future__ import annotations

import logging

import plotly.graph_objects as go

from veris.evaluation.results import EvaluationResult

_LOGGER = logging.getLogger(__name__)


def build_category_accuracy_chart(result: EvaluationResult) -> go.Figure | None:
    """Build the per-category accuracy bar chart for this run.

    Args:
        result: The evaluation run being reported on.

    Returns:
        A bar chart figure, or None if the run didn't compute
        `category_accuracy` (or no category-bearing predictions existed).
    """
    metric = next((m for m in result.summary.metrics if m.metric_name == "category_accuracy"), None)
    per_category = metric.details.get("per_category") if metric is not None else None
    if not per_category:
        _LOGGER.debug("No category_accuracy breakdown available; skipping chart")
        return None

    categories = sorted(per_category)
    accuracies = [
        per_category[category]["correct"] / per_category[category]["total"]
        for category in categories
    ]
    fig = go.Figure(go.Bar(x=categories, y=accuracies))
    fig.update_layout(xaxis_title="Category", yaxis_title="Accuracy", yaxis_range=[0, 1])
    _LOGGER.debug("Built category accuracy chart: categories=%d", len(categories))
    return fig
