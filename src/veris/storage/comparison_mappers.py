"""Conversions between `ComparisonRow` ORM rows and regression Pydantic models.

Split from `mappers.py` (which covers runs) purely to keep both files
under the project's line-count guideline.
"""

from __future__ import annotations

from veris.regression.reports import (
    ComparisonManifest,
    RegressionResult,
    RegressionSummary,
    RuleResult,
)
from veris.regression.results import MetricDelta, PredictionDelta, RunComparison
from veris.storage.orm.comparisons import ComparisonRow, RuleResultRow


def regression_result_to_row(result: RegressionResult, comparison_id: str) -> ComparisonRow:
    """Build a `ComparisonRow` (with `rule_results` populated) from a `RegressionResult`.

    Args:
        result: The comparison result to persist.
        comparison_id: The generated unique id for this comparison.

    Returns:
        A `ComparisonRow` ready to be added to a session.
    """
    comparison = result.comparison
    summary = result.summary
    return ComparisonRow(
        comparison_id=comparison_id,
        baseline_run_id=comparison.baseline_run_id,
        candidate_run_id=comparison.candidate_run_id,
        task_name=comparison.task_name,
        overall_severity=summary.overall_severity,
        overall_regression_score=comparison.overall_regression_score,
        rules_passed=summary.rules_passed,
        rules_failed=summary.rules_failed,
        compared_at=summary.compared_at,
        metric_deltas={
            name: delta.model_dump(mode="json") for name, delta in comparison.metric_deltas.items()
        },
        new_failures=comparison.new_failures,
        resolved_failures=comparison.resolved_failures,
        unchanged_failures=comparison.unchanged_failures,
        prediction_deltas=[delta.model_dump(mode="json") for delta in comparison.prediction_deltas],
        comparison_dir=f"sqlite:{comparison_id}",
        files={"comparisons": "comparisons", "rule_results": "rule_results"},
        created_at=summary.compared_at,
        rule_results=[
            RuleResultRow(
                rule_name=rule.rule_name,
                severity=rule.severity,
                passed=rule.passed,
                message=rule.message,
                details=rule.details,
            )
            for rule in result.rule_results
        ],
    )


def comparison_row_to_result(row: ComparisonRow) -> RegressionResult:
    """Reconstruct a `RegressionResult` from a persisted `ComparisonRow`.

    Args:
        row: The comparison row, with its `rule_results` relationship loaded.

    Returns:
        The reconstructed `RegressionResult`.
    """
    comparison = RunComparison(
        baseline_run_id=row.baseline_run_id,
        candidate_run_id=row.candidate_run_id,
        task_name=row.task_name,
        metric_deltas={
            name: MetricDelta.model_validate(delta) for name, delta in row.metric_deltas.items()
        },
        new_failures=row.new_failures,
        resolved_failures=row.resolved_failures,
        unchanged_failures=row.unchanged_failures,
        prediction_deltas=[
            PredictionDelta.model_validate(delta) for delta in row.prediction_deltas
        ],
        overall_regression_score=row.overall_regression_score,
    )
    rule_results = [
        RuleResult(
            rule_name=rule.rule_name,
            severity=rule.severity,
            passed=rule.passed,
            message=rule.message,
            details=rule.details,
        )
        for rule in row.rule_results
    ]
    summary = RegressionSummary(
        baseline_run_id=row.baseline_run_id,
        candidate_run_id=row.candidate_run_id,
        task_name=row.task_name,
        overall_severity=row.overall_severity,
        rules_passed=row.rules_passed,
        rules_failed=row.rules_failed,
        overall_regression_score=row.overall_regression_score,
        compared_at=row.compared_at,
    )
    return RegressionResult(comparison=comparison, rule_results=rule_results, summary=summary)


def comparison_row_to_manifest(row: ComparisonRow) -> ComparisonManifest:
    """Reconstruct a `ComparisonManifest` from a persisted `ComparisonRow`.

    Args:
        row: The comparison row.

    Returns:
        The reconstructed `ComparisonManifest`.
    """
    return ComparisonManifest(
        comparison_id=row.comparison_id,
        baseline_run_id=row.baseline_run_id,
        candidate_run_id=row.candidate_run_id,
        comparison_dir=row.comparison_dir,
        files=row.files,
        created_at=row.created_at,
    )
