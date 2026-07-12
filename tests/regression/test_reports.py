"""Tests for RuleResult, RegressionSummary, RegressionResult, ComparisonManifest."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.regression.reports import (
    ComparisonManifest,
    RegressionResult,
    RegressionSummary,
    RuleResult,
)
from veris.regression.results import RunComparison


def test_rule_result_parses() -> None:
    """A valid RuleResult parses with default empty details."""
    result = RuleResult(rule_name="accuracy_drop", severity="PASS", passed=True, message="ok")

    assert result.details == {}


def test_rule_result_rejects_unknown_severity() -> None:
    """An unregistered severity name is rejected."""
    with pytest.raises(ValidationError):
        RuleResult(rule_name="accuracy_drop", severity="NOT_A_SEVERITY", passed=True, message="ok")


@pytest.mark.parametrize("field", ["rule_name", "message"])
def test_rule_result_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    kwargs = {"rule_name": "accuracy_drop", "severity": "PASS", "passed": True, "message": "ok"}
    kwargs[field] = "  "
    with pytest.raises(ValidationError):
        RuleResult.model_validate(kwargs)


def _summary_kwargs(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "baseline_run_id": "run-1",
        "candidate_run_id": "run-2",
        "task_name": "email_classification",
        "overall_severity": "PASS",
        "rules_passed": 3,
        "rules_failed": 0,
        "overall_regression_score": 0.0,
        "compared_at": datetime(2026, 1, 1, tzinfo=UTC),
    }
    data.update(overrides)
    return data


def test_regression_summary_parses() -> None:
    """A valid RegressionSummary parses."""
    summary = RegressionSummary.model_validate(_summary_kwargs())

    assert summary.overall_severity == "PASS"


@pytest.mark.parametrize("field", ["baseline_run_id", "candidate_run_id", "task_name"])
def test_regression_summary_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    with pytest.raises(ValidationError):
        RegressionSummary.model_validate(_summary_kwargs(**{field: "  "}))


def test_regression_summary_rejects_unknown_severity() -> None:
    """An unregistered overall_severity is rejected."""
    with pytest.raises(ValidationError):
        RegressionSummary.model_validate(_summary_kwargs(overall_severity="NOT_A_SEVERITY"))


@pytest.mark.parametrize("field", ["rules_passed", "rules_failed"])
def test_regression_summary_rejects_negative_counts(field: str) -> None:
    """Negative rule counts are rejected."""
    with pytest.raises(ValidationError):
        RegressionSummary.model_validate(_summary_kwargs(**{field: -1}))


def test_regression_summary_rejects_naive_timestamp() -> None:
    """A timezone-naive compared_at is rejected."""
    with pytest.raises(ValidationError):
        RegressionSummary.model_validate(_summary_kwargs(compared_at=datetime(2026, 1, 1)))


def test_regression_result_bundles_comparison_rules_and_summary() -> None:
    """RegressionResult holds the comparison, rule results, and summary together."""
    comparison = RunComparison(
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        task_name="email_classification",
        overall_regression_score=0.0,
    )
    rule_result = RuleResult(rule_name="accuracy_drop", severity="PASS", passed=True, message="ok")
    summary = RegressionSummary.model_validate(_summary_kwargs())

    result = RegressionResult(comparison=comparison, rule_results=[rule_result], summary=summary)

    assert result.rule_results == [rule_result]


def test_comparison_manifest_parses() -> None:
    """A valid ComparisonManifest parses."""
    manifest = ComparisonManifest(
        comparison_id="cmp-1",
        baseline_run_id="run-1",
        candidate_run_id="run-2",
        comparison_dir="artifacts/comparisons/cmp-1",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    assert manifest.files == {}


@pytest.mark.parametrize(
    "field", ["comparison_id", "baseline_run_id", "candidate_run_id", "comparison_dir"]
)
def test_comparison_manifest_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    kwargs = {
        "comparison_id": "cmp-1",
        "baseline_run_id": "run-1",
        "candidate_run_id": "run-2",
        "comparison_dir": "artifacts/comparisons/cmp-1",
        "created_at": datetime(2026, 1, 1, tzinfo=UTC),
    }
    kwargs[field] = "  "
    with pytest.raises(ValidationError):
        ComparisonManifest.model_validate(kwargs)
