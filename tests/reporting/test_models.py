"""Tests for `ReportRequest` and `ReportManifest`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from tests.reporting.conftest import make_result
from veris.reporting.models import ReportManifest, ReportRequest


def test_report_request_defaults() -> None:
    """ReportRequest only requires `result`; everything else defaults to empty/None."""
    request = ReportRequest(result=make_result("run-1"))
    assert request.regression is None
    assert request.run_metadata is None
    assert request.artifact_manifest is None
    assert request.history == []
    assert request.comparison_history == []


def test_report_request_is_frozen() -> None:
    """ReportRequest instances are immutable."""
    request = ReportRequest(result=make_result("run-1"))
    with pytest.raises(ValidationError):
        request.history = []  # type: ignore[misc]


def test_report_manifest_rejects_blank_run_id() -> None:
    """ReportManifest rejects a blank run_id."""
    with pytest.raises(ValidationError):
        ReportManifest(
            run_id="   ",
            generated_at=datetime.now(UTC),
            schema_version=1,
            report_version=1,
            included_sections=["overview"],
        )


def test_report_manifest_rejects_naive_timestamp() -> None:
    """ReportManifest rejects a timezone-naive generated_at."""
    with pytest.raises(ValidationError):
        ReportManifest(
            run_id="run-1",
            generated_at=datetime(2026, 1, 1),
            schema_version=1,
            report_version=1,
            included_sections=["overview"],
        )


def test_report_manifest_valid_construction() -> None:
    """A well-formed ReportManifest constructs successfully."""
    manifest = ReportManifest(
        run_id="run-1",
        generated_at=datetime.now(UTC),
        schema_version=1,
        report_version=1,
        included_sections=["overview", "metrics"],
        chart_versions={"accuracy_trend": "1.0"},
    )
    assert manifest.included_sections == ["overview", "metrics"]
