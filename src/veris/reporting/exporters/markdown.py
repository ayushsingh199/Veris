"""Markdown export: a human-readable summary, suitable for PRs and Slack."""

from __future__ import annotations

import logging

from veris.reporting.exporters.registry import register_exporter
from veris.reporting.models import ReportManifest
from veris.reporting.view_models.report import ReportViewModel
from veris.reporting.view_models.sections import (
    MetricSection,
    PredictionSection,
    RuleResultsSection,
)

_LOGGER = logging.getLogger(__name__)


def export_markdown(view_model: ReportViewModel, manifest: ReportManifest) -> str:
    """Render a report as a Markdown document.

    Args:
        view_model: The report content to export.
        manifest: The manifest describing this report.

    Returns:
        A Markdown document as a string.
    """
    overview = view_model.overview
    lines = [
        f"# Veris Report — {overview.task_name} ({overview.run_id})",
        "",
        f"Generated {view_model.generated_at_display} · report v{manifest.report_version}",
        "",
        "## Overview",
        "",
        f"- Status: {overview.status_badge.label}",
        f"- Model: {overview.model} ({overview.provider})",
        f"- Success rate: {overview.success_rate_display}",
        f"- Records: {overview.successful_predictions}/{overview.total_records}",
        f"- Duration: {overview.duration_display}",
        "",
    ]
    lines.extend(_metrics_section(view_model.metrics))
    if view_model.regression is not None:
        regression = view_model.regression
        lines.extend(
            [
                "## Regression Summary",
                "",
                f"- Overall severity: {regression.overall_severity_badge.label}",
                f"- Regression score: {regression.regression_score_display}",
                f"- Rules passed/failed: {regression.rules_passed}/{regression.rules_failed}",
                "",
            ]
        )
    if view_model.rule_results is not None:
        lines.extend(_rule_results_section(view_model.rule_results))
    lines.extend(_predictions_section(view_model.predictions))
    document = "\n".join(lines)
    _LOGGER.info("Exported report to Markdown: run_id=%s bytes=%d", manifest.run_id, len(document))
    return document


def _metrics_section(metrics: MetricSection) -> list[str]:
    """Build the Markdown "## Metrics" section.

    Args:
        metrics: The report's metric section.

    Returns:
        The section's Markdown lines.
    """
    lines = ["## Metrics", "", "| Metric | Value | Baseline | Delta |", "|---|---|---|---|"]
    for row in metrics.rows:
        lines.append(
            f"| {row.name} | {row.display_value} | {row.baseline_display_value or '—'} "
            f"| {row.delta_display or '—'} |"
        )
    lines.append("")
    return lines


def _rule_results_section(rule_results: RuleResultsSection) -> list[str]:
    """Build the Markdown "## Rule Results" section.

    Args:
        rule_results: The report's rule results section.

    Returns:
        The section's Markdown lines.
    """
    lines = ["## Rule Results", "", "| Rule | Severity | Outcome | Message |", "|---|---|---|---|"]
    for row in rule_results.rows:
        lines.append(
            f"| {row.rule_name} | {row.severity_badge.label} | {row.pass_fail_badge.label} "
            f"| {row.message} |"
        )
    lines.append("")
    return lines


def _predictions_section(predictions: PredictionSection) -> list[str]:
    """Build the Markdown "## Prediction Diffs" section.

    Args:
        predictions: The report's prediction section.

    Returns:
        The section's Markdown lines.
    """
    lines = [
        f"## Prediction Diffs (showing {predictions.total_shown} of {predictions.total_available})",
        "",
        "| Record | Status | Error |",
        "|---|---|---|",
    ]
    for row in predictions.rows:
        lines.append(f"| {row.record_id} | {row.status_badge.label} | {row.error or '—'} |")
    lines.append("")
    return lines


register_exporter("markdown", export_markdown)
