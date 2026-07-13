"""Tests for `build_rule_results_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_regression_result
from veris.reporting.sections.rule_results import build_rule_results_section


def test_rule_results_section_is_none_without_regression_data() -> None:
    """No comparison data means no rule results section."""
    assert build_rule_results_section(None) is None


def test_rule_results_section_populates_one_row_per_rule() -> None:
    """Each RuleResult becomes one row with severity and pass/fail badges."""
    regression = make_regression_result(
        baseline_run_id="run-1", candidate_run_id="run-2", overall_severity="CRITICAL"
    )
    section = build_rule_results_section(regression)

    assert section is not None
    assert len(section.rows) == 1
    row = section.rows[0]
    assert row.rule_name == "accuracy_drop"
    assert row.severity_badge.label == "CRITICAL"
    assert row.pass_fail_badge.label == "Fail"
    assert row.message == "checked accuracy"


def test_rule_results_section_is_none_when_rule_results_empty() -> None:
    """A regression result with an empty rule_results list yields no section."""
    regression = make_regression_result(baseline_run_id="run-1", candidate_run_id="run-2")
    regression = regression.model_copy(update={"rule_results": []})
    assert build_rule_results_section(regression) is None
