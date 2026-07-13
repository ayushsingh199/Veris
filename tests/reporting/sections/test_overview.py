"""Tests for `build_overview_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_regression_result, make_result
from veris.reporting.sections.overview import build_overview_section


def test_overview_without_regression_uses_completed_badge() -> None:
    """With no regression data, a fully successful run gets a 'Completed'/pass badge."""
    result = make_result("run-1")
    section = build_overview_section(result, None)

    assert section.run_id == "run-1"
    assert section.status_badge.label == "Completed"
    assert section.status_badge.variant == "pass"
    assert section.success_rate_display == "100.0%"


def test_overview_without_regression_and_with_failures_uses_warning_badge() -> None:
    """A run with failures (no regression data) gets a warning badge, not a critical one."""
    from tests.reporting.conftest import make_prediction, make_summary

    result = make_result(
        "run-1",
        predictions=[make_prediction("rec-1", error="boom", actual_output=None)],
        summary=make_summary("run-1", total_records=1, successful=0, failed=1),
    )
    section = build_overview_section(result, None)
    assert section.status_badge.variant == "warning"
    assert section.success_rate_display == "0.0%"


def test_overview_with_regression_uses_severity_badge() -> None:
    """With regression data, the status badge reflects the comparison's overall severity."""
    result = make_result("run-2")
    regression = make_regression_result(
        baseline_run_id="run-1", candidate_run_id="run-2", overall_severity="CRITICAL"
    )
    section = build_overview_section(result, regression)
    assert section.status_badge.label == "CRITICAL"
    assert section.status_badge.variant == "critical"


def test_overview_includes_task_and_provenance() -> None:
    """The overview section carries task/model/provider/version identity fields."""
    result = make_result("run-1")
    section = build_overview_section(result, None)
    assert section.task_name == "email_classification"
    assert section.model == "gpt-4o-mini"
    assert section.provider == "mock"
    assert section.prompt_version == "v1"
    assert section.dataset_version == "v1"
