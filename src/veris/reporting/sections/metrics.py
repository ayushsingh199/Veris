"""Metrics section: every computed metric, with a baseline delta when available."""

from __future__ import annotations

import logging

from veris.evaluation.results import EvaluationResult
from veris.regression.reports import RegressionResult
from veris.regression.results import MetricDelta
from veris.reporting.formatting import format_metric_value
from veris.reporting.view_models.sections import MetricRowVM, MetricSection

_LOGGER = logging.getLogger(__name__)


def build_metric_section(
    result: EvaluationResult, regression: RegressionResult | None
) -> MetricSection:
    """Build the report's metrics section.

    Args:
        result: The evaluation run being reported on.
        regression: A baseline-vs-candidate comparison for this run, if any.

    Returns:
        The populated `MetricSection`.
    """
    deltas = regression.comparison.metric_deltas if regression is not None else {}
    rows = [
        _build_row(metric.metric_name, metric.value, deltas.get(metric.metric_name))
        for metric in result.summary.metrics
    ]
    _LOGGER.debug("Built metric section: run_id=%s metrics=%d", result.run_id, len(rows))
    return MetricSection(rows=rows)


def _build_row(metric_name: str, value: float, delta: MetricDelta | None) -> MetricRowVM:
    """Build one metric row, with baseline/delta/trend when a `MetricDelta` is available.

    Args:
        metric_name: The metric's registered name.
        value: The metric's value for the candidate (current) run.
        delta: The metric's baseline-vs-candidate delta, if a comparison was run.

    Returns:
        The populated `MetricRowVM`.
    """
    if delta is None:
        return MetricRowVM(name=metric_name, display_value=format_metric_value(metric_name, value))

    trend = "up" if delta.delta > 0 else "down" if delta.delta < 0 else "flat"
    return MetricRowVM(
        name=metric_name,
        display_value=format_metric_value(metric_name, value),
        baseline_display_value=format_metric_value(metric_name, delta.baseline_value),
        delta_display=f"{delta.delta:+.4g}",
        trend=trend,
    )
