"""Regression summary section: the rolled-up outcome of a comparison."""

from __future__ import annotations

import logging

from veris.regression.reports import RegressionResult
from veris.reporting.formatting import format_datetime, format_percent, severity_badge
from veris.reporting.view_models.sections import RegressionSection

_LOGGER = logging.getLogger(__name__)


def build_regression_section(regression: RegressionResult | None) -> RegressionSection | None:
    """Build the report's regression summary section.

    Args:
        regression: A baseline-vs-candidate comparison for this run, if any.

    Returns:
        The populated `RegressionSection`, or None if no comparison was run.
    """
    if regression is None:
        _LOGGER.debug("No regression data supplied; skipping regression section")
        return None

    comparison = regression.comparison
    summary = regression.summary
    _LOGGER.debug(
        "Built regression section: candidate=%s severity=%s",
        comparison.candidate_run_id,
        summary.overall_severity,
    )
    return RegressionSection(
        baseline_run_id=comparison.baseline_run_id,
        candidate_run_id=comparison.candidate_run_id,
        overall_severity_badge=severity_badge(summary.overall_severity),
        regression_score_display=format_percent(comparison.overall_regression_score),
        rules_passed=summary.rules_passed,
        rules_failed=summary.rules_failed,
        compared_at_display=format_datetime(summary.compared_at),
        new_failures_count=len(comparison.new_failures),
        resolved_failures_count=len(comparison.resolved_failures),
        unchanged_failures_count=len(comparison.unchanged_failures),
    )
