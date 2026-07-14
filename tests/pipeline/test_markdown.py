"""Tests for `render_pr_comment()`."""

from __future__ import annotations

from datetime import UTC, datetime

from veris.pipeline.markdown import render_pr_comment
from veris.regression.reports import RegressionResult, RegressionSummary, RuleResult
from veris.regression.results import MetricDelta, RunComparison


def _make_regression(
    *,
    overall_severity: str = "WARNING",
    metric_deltas: dict[str, MetricDelta] | None = None,
) -> RegressionResult:
    comparison = RunComparison(
        baseline_run_id="run-a",
        candidate_run_id="run-b",
        task_name="email_classification",
        metric_deltas=metric_deltas or {},
        new_failures=["rec-1"],
        resolved_failures=["rec-2"],
        overall_regression_score=0.1,
    )
    summary = RegressionSummary(
        baseline_run_id="run-a",
        candidate_run_id="run-b",
        task_name="email_classification",
        overall_severity=overall_severity,
        rules_passed=3,
        rules_failed=2,
        overall_regression_score=0.1,
        compared_at=datetime.now(UTC),
    )
    rule_results = [
        RuleResult(rule_name="accuracy_drop", severity=overall_severity, passed=False, message="x")
    ]
    return RegressionResult(comparison=comparison, rule_results=rule_results, summary=summary)


def test_no_baseline_case_renders_without_crashing() -> None:
    """When there's no comparison, the comment still renders a coherent message."""
    body = render_pr_comment(
        task_name="email_classification",
        candidate_run_id="run-b",
        baseline_run_id=None,
        regression=None,
        report_url=None,
    )
    assert "NO BASELINE" in body
    assert "run-b" in body
    assert "none (first run)" in body


def test_verdict_icon_matches_severity() -> None:
    """The verdict line's icon and text reflect overall_severity."""
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(overall_severity="CRITICAL"),
        report_url=None,
    )
    assert ":rotating_light: CRITICAL" in body


def test_includes_run_ids_and_baseline() -> None:
    """Part E: run ids and the baseline used are both present."""
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-candidate",
        baseline_run_id="run-baseline",
        regression=_make_regression(),
        report_url=None,
    )
    assert "run-candidate" in body
    assert "run-baseline" in body


def test_includes_regression_summary_counts() -> None:
    """New/resolved failure counts and rule pass counts are surfaced."""
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(),
        report_url=None,
    )
    assert "New failures: 1" in body
    assert "Resolved failures: 1" in body
    assert "Rules passed: 3/5" in body


def test_metric_deltas_table_lists_every_metric() -> None:
    """Every shared metric appears in the deltas table, sorted by name."""
    deltas = {
        "accuracy": MetricDelta(
            metric_name="accuracy",
            baseline_value=0.9,
            candidate_value=0.8,
            delta=-0.1,
            percent_change=-0.111,
        ),
        "latency": MetricDelta(
            metric_name="latency",
            baseline_value=100.0,
            candidate_value=120.0,
            delta=20.0,
            percent_change=0.2,
        ),
    }
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(metric_deltas=deltas),
        report_url=None,
    )
    assert "| accuracy | 0.9 | 0.8 |" in body
    assert "| latency | 100 | 120 |" in body


def test_top_regressions_and_improvements_are_ranked_and_separated() -> None:
    """Negative deltas appear under Top Regressions, positive under Top Improvements."""
    deltas = {
        "accuracy": MetricDelta(
            metric_name="accuracy",
            baseline_value=0.9,
            candidate_value=0.5,
            delta=-0.4,
            percent_change=-0.44,
        ),
        "latency": MetricDelta(
            metric_name="latency",
            baseline_value=100.0,
            candidate_value=50.0,
            delta=-50.0,
            percent_change=-0.5,
        ),
        "cost": MetricDelta(
            metric_name="cost",
            baseline_value=1.0,
            candidate_value=1.5,
            delta=0.5,
            percent_change=0.5,
        ),
    }
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(metric_deltas=deltas),
        report_url=None,
    )
    assert "**Top Regressions**" in body
    assert "**Top Improvements**" in body
    regressions_section = body.split("**Top Regressions**")[1].split("**Top Improvements**")[0]
    assert "accuracy" in regressions_section
    assert "latency" in regressions_section
    assert "cost" not in regressions_section


def test_report_url_present_links_to_report() -> None:
    """When report_url is set, the closing line links to it."""
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(),
        report_url="https://example.com/report.html",
    )
    assert "[view the HTML report](https://example.com/report.html)" in body


def test_report_url_absent_notes_no_report_was_generated() -> None:
    """When report_url is None, the closing line says so rather than a broken link."""
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(),
        report_url=None,
    )
    assert "were not generated" in body


def test_no_shared_metrics_shows_placeholder() -> None:
    """An empty metric_deltas dict renders a placeholder line instead of an empty table."""
    body = render_pr_comment(
        task_name="t",
        candidate_run_id="run-b",
        baseline_run_id="run-a",
        regression=_make_regression(metric_deltas={}),
        report_url=None,
    )
    assert "No metrics were present in both" in body
