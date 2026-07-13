"""Tests for the Markdown exporter."""

from __future__ import annotations

from tests.reporting.conftest import make_regression_result, make_result
from veris.reporting.builder import ReportBuilder
from veris.reporting.exporters.markdown import export_markdown
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportRequest


def test_export_markdown_includes_overview_and_metrics() -> None:
    """The Markdown document has an overview heading and a metrics table."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    document = export_markdown(view_model, manifest)
    assert "# Veris Report" in document
    assert "run-1" in document
    assert "## Overview" in document
    assert "## Metrics" in document
    assert "| accuracy |" in document


def test_export_markdown_includes_regression_and_rule_results_when_present() -> None:
    """Regression/rule-results sections appear only when that data was supplied."""
    request_without = ReportRequest(result=make_result("run-1"))
    view_model_without = ReportBuilder().build(request_without)
    manifest_without = build_report_manifest(request_without, view_model_without)
    without = export_markdown(view_model_without, manifest_without)
    assert "## Regression Summary" not in without
    assert "## Rule Results" not in without

    regression = make_regression_result(baseline_run_id="run-1", candidate_run_id="run-2")
    request_with = ReportRequest(result=make_result("run-2"), regression=regression)
    view_model = ReportBuilder().build(request_with)
    manifest = build_report_manifest(request_with, view_model)
    with_regression = export_markdown(view_model, manifest)

    assert "## Regression Summary" in with_regression
    assert "## Rule Results" in with_regression
    assert "accuracy_drop" in with_regression
