"""Tests for the JSON exporter."""

from __future__ import annotations

import json

from tests.reporting.conftest import make_result
from veris.reporting.builder import ReportBuilder
from veris.reporting.exporters.json_export import export_json
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportRequest


def test_export_json_round_trips_manifest_and_report() -> None:
    """The JSON document contains both the manifest and the full view model, parseable."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    document = export_json(view_model, manifest)
    payload = json.loads(document)

    assert payload["manifest"]["run_id"] == "run-1"
    assert payload["report"]["overview"]["run_id"] == "run-1"
    assert payload["report"]["metrics"]["rows"]


def test_export_json_is_pretty_printed() -> None:
    """The exported JSON is indented, not a single compact line."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)

    document = export_json(view_model, manifest)
    assert document.count("\n") > 5
