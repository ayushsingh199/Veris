"""Tests for `build_report_manifest`."""

from __future__ import annotations

from tests.reporting.conftest import make_history, make_regression_result, make_result
from veris.reporting.builder import ReportBuilder
from veris.reporting.manifest import REPORT_SCHEMA_VERSION, REPORT_VERSION, build_report_manifest
from veris.reporting.models import ReportRequest


def test_manifest_lists_only_populated_optional_sections() -> None:
    """included_sections includes the always-present ones plus only populated optional ones."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    assert manifest.run_id == "run-1"
    assert manifest.schema_version == REPORT_SCHEMA_VERSION
    assert manifest.report_version == REPORT_VERSION
    assert set(manifest.included_sections) == {"overview", "metrics", "predictions", "run_metadata"}
    assert manifest.chart_versions == {}


def test_manifest_includes_optional_sections_when_present() -> None:
    """Supplying regression/history data adds those section names to the manifest."""
    history = make_history(5)
    regression = make_regression_result(baseline_run_id="run-4", candidate_run_id="run-5")
    request = ReportRequest(
        result=make_result("run-5"),
        regression=regression,
        run_metadata=history[-1],
        history=history,
    )
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    assert "regression" in manifest.included_sections
    assert "rule_results" in manifest.included_sections
    assert "timeline" in manifest.included_sections
    assert "storage_metadata" in manifest.included_sections
    assert manifest.chart_versions  # at least one chart rendered
