"""Smoke tests for the top-level `veris.reporting` package exports."""

from __future__ import annotations

from tests.reporting.conftest import make_result
from veris.reporting import (
    ReportBuilder,
    ReportRequest,
    build_report_manifest,
    create_default_report_builder,
    export_report,
    list_export_formats,
)


def test_create_default_report_builder_returns_a_working_builder() -> None:
    """create_default_report_builder() returns a ReportBuilder that can build a real report."""
    builder = create_default_report_builder()
    assert isinstance(builder, ReportBuilder)

    request = ReportRequest(result=make_result("run-1"))
    view_model = builder.build(request)
    manifest = build_report_manifest(request, view_model)

    assert "html" in list_export_formats()
    html = export_report("html", view_model, manifest)
    assert "run-1" in html
