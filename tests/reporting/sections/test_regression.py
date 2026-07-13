"""Tests for `build_regression_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_regression_result
from veris.reporting.sections.regression import build_regression_section


def test_regression_section_is_none_without_regression_data() -> None:
    """No comparison data means no regression section."""
    assert build_regression_section(None) is None


def test_regression_section_populates_from_comparison() -> None:
    """The section surfaces severity, score, rule counts, and failure counts."""
    regression = make_regression_result(
        baseline_run_id="run-1", candidate_run_id="run-2", overall_severity="WARNING"
    )
    section = build_regression_section(regression)

    assert section is not None
    assert section.baseline_run_id == "run-1"
    assert section.candidate_run_id == "run-2"
    assert section.overall_severity_badge.label == "WARNING"
    assert section.regression_score_display == "10.0%"
    assert section.new_failures_count == 1
    assert section.resolved_failures_count == 0
    assert section.unchanged_failures_count == 0
