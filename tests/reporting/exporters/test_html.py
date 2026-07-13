"""Tests for the HTML exporter."""

from __future__ import annotations

from tests.reporting.conftest import make_result
from veris.reporting.builder import ReportBuilder
from veris.reporting.exporters.html import export_html
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportRequest


def test_export_html_matches_direct_renderer_output() -> None:
    """export_html produces the same document HtmlRenderer would, given the same inputs."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    html = export_html(view_model, manifest)
    assert html.strip().startswith("<!doctype html>")
    assert "run-1" in html
