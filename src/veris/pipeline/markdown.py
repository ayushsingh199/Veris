"""`render_pr_comment()`: the one place GitHub-flavored Markdown is hardcoded.

A pure function — explicit typed parameters in, a Markdown string out —
mirroring the section-builder pattern from `veris.reporting`: no
`PipelineContext` blob is passed in, so this module is trivially testable
without constructing a full pipeline run. Every `SCMProvider` (GitHub
today, GitLab or Azure DevOps later) can post this same string, since
GitHub-flavored Markdown (tables, checkboxes, `<details>`) is understood
by every major SCM platform's comment renderer.
"""

from __future__ import annotations

from veris.regression.reports import RegressionResult
from veris.regression.results import MetricDelta

_VERDICT_ICONS = {
    "PASS": ":white_check_mark:",
    "WARNING": ":warning:",
    "CRITICAL": ":rotating_light:",
}
_TOP_METRICS_LIMIT = 5


def render_pr_comment(
    *,
    task_name: str,
    candidate_run_id: str,
    baseline_run_id: str | None,
    regression: RegressionResult | None,
    report_url: str | None,
) -> str:
    """Render a rich Markdown PR comment summarizing one evaluation run.

    Args:
        task_name: The evaluated task's registered name.
        candidate_run_id: The evaluation run this comment reports on.
        baseline_run_id: The baseline run compared against, or None if no
            comparison was possible (e.g. the task's first-ever run).
        regression: The comparison result, or None if no baseline was available.
        report_url: A link to the run's full HTML report, if one was generated.

    Returns:
        A complete Markdown document, ready to post via `SCMProvider.post_pr_comment`.
    """
    lines = [
        f"## Veris Evaluation Report: `{task_name}`",
        "",
        _verdict_line(regression),
        "",
        _run_summary_table(candidate_run_id, baseline_run_id),
    ]
    if regression is not None:
        lines += ["", _regression_summary(regression), "", _metric_deltas_table(regression)]
        top_regressions = _ranked_metrics(regression.comparison.metric_deltas, worsening=True)
        top_improvements = _ranked_metrics(regression.comparison.metric_deltas, worsening=False)
        if top_regressions:
            lines += ["", _metrics_list("Top Regressions", top_regressions)]
        if top_improvements:
            lines += ["", _metrics_list("Top Improvements", top_improvements)]
    else:
        lines += ["", "_No baseline is available yet for this task; nothing to compare against._"]

    lines += ["", _charts_and_report_line(report_url)]
    return "\n".join(lines) + "\n"


def _verdict_line(regression: RegressionResult | None) -> str:
    """Render the top-line overall verdict.

    Args:
        regression: The comparison result, or None if no baseline was available.

    Returns:
        A single Markdown line stating the verdict.
    """
    if regression is None:
        return "**Verdict:** :large_blue_circle: NO BASELINE"
    severity = regression.summary.overall_severity
    icon = _VERDICT_ICONS.get(severity, ":question:")
    return f"**Verdict:** {icon} {severity}"


def _run_summary_table(candidate_run_id: str, baseline_run_id: str | None) -> str:
    """Render the run-identification table (Part E: 'Run IDs', 'Baseline used').

    Args:
        candidate_run_id: The evaluation run this comment reports on.
        baseline_run_id: The baseline run compared against, or None.

    Returns:
        A two-column Markdown table.
    """
    baseline_display = f"`{baseline_run_id}`" if baseline_run_id else "_none (first run)_"
    return (
        "| | |\n"
        "|---|---|\n"
        f"| **Candidate Run** | `{candidate_run_id}` |\n"
        f"| **Baseline Run** | {baseline_display} |"
    )


def _regression_summary(regression: RegressionResult) -> str:
    """Render the rule pass/fail and new/resolved failure counts.

    Args:
        regression: The comparison result to summarize.

    Returns:
        A Markdown bullet list.
    """
    summary = regression.summary
    comparison = regression.comparison
    total_rules = summary.rules_passed + summary.rules_failed
    return (
        "**Regression Summary**\n\n"
        f"- Rules passed: {summary.rules_passed}/{total_rules}\n"
        f"- Regression score: {summary.overall_regression_score:.1%}\n"
        f"- New failures: {len(comparison.new_failures)}\n"
        f"- Resolved failures: {len(comparison.resolved_failures)}"
    )


def _metric_deltas_table(regression: RegressionResult) -> str:
    """Render every metric's baseline/candidate/delta as a Markdown table (Part E: 'Metric deltas').

    Args:
        regression: The comparison result to render deltas for.

    Returns:
        A Markdown table, or a placeholder line if there are no shared metrics.
    """
    deltas = regression.comparison.metric_deltas
    if not deltas:
        return "_No metrics were present in both the baseline and candidate runs._"
    rows = [
        f"| {name} | {d.baseline_value:.4g} | {d.candidate_value:.4g} | "
        f"{d.delta:+.4g} ({_format_percent(d.percent_change)}) |"
        for name, d in sorted(deltas.items())
    ]
    header = "| Metric | Baseline | Candidate | Delta |\n|---|---|---|---|"
    return "\n".join([header, *rows])


def _ranked_metrics(deltas: dict[str, MetricDelta], *, worsening: bool) -> list[MetricDelta]:
    """Rank metrics by the magnitude of their change in one direction.

    Args:
        deltas: metric_name -> MetricDelta from the comparison.
        worsening: If True, rank metrics that dropped (negative delta) worst
            first; if False, rank metrics that rose (positive delta) best first.

    Returns:
        Up to `_TOP_METRICS_LIMIT` metrics moving in the requested direction,
        most-changed first.
    """
    candidates = [d for d in deltas.values() if (d.delta < 0) == worsening and d.delta != 0]
    candidates.sort(key=lambda d: abs(d.delta), reverse=True)
    return candidates[:_TOP_METRICS_LIMIT]


def _metrics_list(heading: str, metrics: list[MetricDelta]) -> str:
    """Render a ranked metric list under a bold heading.

    Args:
        heading: The section heading, e.g. `'Top Regressions'`.
        metrics: The metrics to list, in display order.

    Returns:
        A Markdown bullet list under `**{heading}**`.
    """
    bullets = "\n".join(
        f"- `{d.metric_name}`: {d.delta:+.4g} ({_format_percent(d.percent_change)})"
        for d in metrics
    )
    return f"**{heading}**\n\n{bullets}"


def _format_percent(percent_change: float | None) -> str:
    """Format an optional percent-change value for display.

    Args:
        percent_change: The fractional change, or None if the baseline was zero.

    Returns:
        A percentage string, or `'n/a'` if `percent_change` is None.
    """
    return f"{percent_change:+.1%}" if percent_change is not None else "n/a"


def _charts_and_report_line(report_url: str | None) -> str:
    """Render the closing line covering charts and the full report link (Part E).

    Args:
        report_url: A link to the run's full HTML report, if one was generated.

    Returns:
        A Markdown line. Charts are deliberately not inlined — Plotly
        output isn't practical inside a PR comment — so this line always
        points readers to the full report instead.
    """
    if report_url:
        return f":bar_chart: Charts and full details: [view the HTML report]({report_url})"
    return ":bar_chart: Charts and full details were not generated for this run."
