"""Tests for the exporter registry: registration, dispatch, unknown formats."""

from __future__ import annotations

import pytest

from tests.reporting.conftest import make_result
from veris.reporting.builder import ReportBuilder
from veris.reporting.exceptions import UnsupportedExportFormatError
from veris.reporting.exporters.registry import export_report, list_export_formats, register_exporter
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportManifest, ReportRequest
from veris.reporting.view_models.report import ReportViewModel


def test_html_json_markdown_are_registered_by_default() -> None:
    """Importing the exporters package registers all three built-in formats."""
    import veris.reporting.exporters  # noqa: F401  (import triggers registration)

    assert set(list_export_formats()) >= {"html", "json", "markdown"}


def test_export_report_dispatches_to_the_registered_function() -> None:
    """export_report calls the function registered under the requested format name."""
    calls: list[tuple[ReportViewModel, ReportManifest]] = []

    def _fake_exporter(view_model: ReportViewModel, manifest: ReportManifest) -> str:
        calls.append((view_model, manifest))
        return "rendered"

    register_exporter("test-format", _fake_exporter)

    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    result = export_report("test-format", view_model, manifest)
    assert result == "rendered"
    assert calls == [(view_model, manifest)]


def test_export_report_raises_for_unknown_format() -> None:
    """An unregistered format name raises UnsupportedExportFormatError."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    with pytest.raises(UnsupportedExportFormatError):
        export_report("pdf", view_model, manifest)


def test_register_exporter_rejects_blank_name() -> None:
    """A blank format name is rejected."""
    with pytest.raises(ValueError, match="blank"):
        register_exporter("   ", lambda vm, m: "")


def test_register_exporter_allows_overwriting_an_existing_format() -> None:
    """Re-registering an existing format name overwrites it rather than raising."""
    register_exporter("overwrite-me", lambda vm, m: "first")
    register_exporter("overwrite-me", lambda vm, m: "second")

    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)
    assert export_report("overwrite-me", view_model, manifest) == "second"
