"""Overview section: the report's top-of-page summary."""

from __future__ import annotations

import logging

from veris.evaluation.results import EvaluationResult
from veris.regression.reports import RegressionResult
from veris.reporting.formatting import (
    format_datetime,
    format_duration,
    format_percent,
    severity_badge,
)
from veris.reporting.view_models.badges import Badge
from veris.reporting.view_models.sections import OverviewSection

_LOGGER = logging.getLogger(__name__)


def build_overview_section(
    result: EvaluationResult, regression: RegressionResult | None
) -> OverviewSection:
    """Build the report's overview section.

    Args:
        result: The evaluation run being reported on.
        regression: A baseline-vs-candidate comparison for this run, if any.

    Returns:
        The populated `OverviewSection`.
    """
    summary = result.summary
    success_rate = (
        summary.successful_predictions / summary.total_records if summary.total_records else 0.0
    )
    if regression is not None:
        status_badge = severity_badge(regression.summary.overall_severity)
    else:
        status_badge = Badge(
            label="Completed",
            variant="pass" if summary.failed_predictions == 0 else "warning",
        )
    _LOGGER.debug(
        "Built overview section: run_id=%s has_regression=%s", result.run_id, regression is not None
    )
    return OverviewSection(
        run_id=result.run_id,
        task_name=result.task.task_name,
        model=result.task.model,
        provider=result.task.provider,
        prompt_version=result.task.prompt_version,
        dataset_version=result.task.dataset_version,
        status_badge=status_badge,
        total_records=summary.total_records,
        successful_predictions=summary.successful_predictions,
        failed_predictions=summary.failed_predictions,
        success_rate_display=format_percent(success_rate),
        duration_display=format_duration(summary.duration_seconds),
        started_at_display=format_datetime(summary.started_at),
    )
