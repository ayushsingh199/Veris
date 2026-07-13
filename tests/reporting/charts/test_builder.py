"""Tests for `build_chart_section` orchestration."""

from __future__ import annotations

from tests.reporting.conftest import make_history, make_regression_result, make_result
from veris.reporting.charts.builder import build_chart_section
from veris.reporting.models import ReportRequest


def test_build_chart_section_omits_all_charts_with_no_history() -> None:
    """With no history or comparison history, no chart has enough data to render."""
    request = ReportRequest(result=make_result("run-1"))
    section = build_chart_section(request)
    assert section.charts == {}


def test_build_chart_section_includes_history_dependent_charts() -> None:
    """Sufficient run history produces the trend and run-timeline charts."""
    request = ReportRequest(result=make_result("run-5"), history=make_history(5))
    section = build_chart_section(request)

    assert "accuracy_trend" in section.charts
    assert "run_timeline" in section.charts
    assert "regression_timeline" not in section.charts
    assert "severity_distribution" not in section.charts


def test_build_chart_section_includes_comparison_dependent_charts() -> None:
    """Sufficient comparison history produces the regression charts."""
    comparisons = [
        make_regression_result(baseline_run_id="a", candidate_run_id="b").summary,
        make_regression_result(baseline_run_id="c", candidate_run_id="d").summary,
    ]
    request = ReportRequest(result=make_result("run-1"), comparison_history=comparisons)
    section = build_chart_section(request)

    assert "regression_timeline" in section.charts
    assert "severity_distribution" in section.charts
