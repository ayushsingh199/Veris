"""Shared fixtures and builders for storage layer tests."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest

from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import EvaluationResult, EvaluationSummary, MetricResult
from veris.regression.reports import RegressionResult, RegressionSummary, RuleResult
from veris.regression.results import RunComparison
from veris.storage.database import Database
from veris.storage.sqlite import SQLiteRunStore


def make_task(**overrides: Any) -> EvaluationTask:
    """Build a minimal valid EvaluationTask for storage tests."""
    data: dict[str, Any] = {
        "task_name": "email_classification",
        "description": "test",
        "provider": "mock",
        "model": "gpt-4o-mini",
        "prompt_version": "v1",
        "dataset_version": "v1",
        "metrics": ["accuracy"],
    }
    data.update(overrides)
    return EvaluationTask.model_validate(data)


def make_prediction(
    record_id: str,
    *,
    error: str | None = None,
    actual_output: dict[str, Any] | None = None,
) -> PredictionRecord:
    """Build a PredictionRecord; succeeds unless `error` is given."""
    if error is None and actual_output is None:
        actual_output = {"label": "a"}
    return PredictionRecord(
        record_id=record_id,
        input={"text": "hello"},
        expected_output={"label": "a"},
        actual_output=actual_output,
        error=error,
        latency_ms=42.0,
        input_tokens=10,
        output_tokens=5,
        total_tokens=15,
        estimated_cost=0.001,
        timestamp=datetime.now(UTC),
    )


def make_summary(
    run_id: str,
    *,
    task_name: str = "email_classification",
    metrics: list[MetricResult] | None = None,
    total_records: int = 2,
    successful: int = 2,
    failed: int = 0,
    started_at: datetime | None = None,
) -> EvaluationSummary:
    """Build a minimal valid EvaluationSummary for storage tests."""
    now = started_at or datetime.now(UTC)
    return EvaluationSummary(
        run_id=run_id,
        task_name=task_name,
        total_records=total_records,
        successful_predictions=successful,
        failed_predictions=failed,
        metrics=(
            metrics if metrics is not None else [MetricResult(metric_name="accuracy", value=0.9)]
        ),
        started_at=now,
        completed_at=now,
        duration_seconds=1.0,
    )


def make_result(
    run_id: str,
    *,
    task: EvaluationTask | None = None,
    predictions: list[PredictionRecord] | None = None,
    summary: EvaluationSummary | None = None,
    started_at: datetime | None = None,
) -> EvaluationResult:
    """Build a full EvaluationResult with sensible defaults for storage tests."""
    resolved_task = task or make_task()
    resolved_predictions = (
        predictions
        if predictions is not None
        else [make_prediction("rec-1"), make_prediction("rec-2")]
    )
    resolved_summary = summary or make_summary(
        run_id,
        task_name=resolved_task.task_name,
        total_records=len(resolved_predictions),
        started_at=started_at,
    )
    return EvaluationResult(
        run_id=run_id,
        task=resolved_task,
        predictions=resolved_predictions,
        summary=resolved_summary,
        log_lines=["starting", "done"],
    )


def make_regression_result(
    *,
    baseline_run_id: str,
    candidate_run_id: str,
    task_name: str = "email_classification",
    overall_severity: str = "PASS",
) -> RegressionResult:
    """Build a minimal, valid RegressionResult for comparison persistence tests."""
    comparison = RunComparison(
        baseline_run_id=baseline_run_id,
        candidate_run_id=candidate_run_id,
        task_name=task_name,
        new_failures=["rec-3"],
        overall_regression_score=0.1,
    )
    rule_results = [
        RuleResult(
            rule_name="accuracy_drop",
            severity=overall_severity,
            passed=overall_severity == "PASS",
            message="checked accuracy",
        )
    ]
    summary = RegressionSummary(
        baseline_run_id=baseline_run_id,
        candidate_run_id=candidate_run_id,
        task_name=task_name,
        overall_severity=overall_severity,
        rules_passed=1 if overall_severity == "PASS" else 0,
        rules_failed=0 if overall_severity == "PASS" else 1,
        overall_regression_score=0.1,
        compared_at=datetime.now(UTC),
    )
    return RegressionResult(comparison=comparison, rule_results=rule_results, summary=summary)


@pytest.fixture
def database() -> Iterator[Database]:
    """An in-memory SQLite database with the schema already created."""
    db = Database("sqlite:///:memory:")
    db.create_schema()
    yield db


@pytest.fixture
def store(database: Database) -> SQLiteRunStore:
    """A `SQLiteRunStore` backed by an in-memory database."""
    return SQLiteRunStore(database)
