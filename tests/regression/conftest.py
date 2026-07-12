"""Shared fixtures and helpers for regression engine tests."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import EvaluationResult, EvaluationSummary, MetricResult


def make_task(**overrides: Any) -> EvaluationTask:
    """Build a minimal valid EvaluationTask for regression tests."""
    data: dict[str, Any] = {
        "task_name": "email_classification",
        "description": "test",
        "provider": "mock",
        "model": "gpt-4o-mini",
        "metrics": ["accuracy"],
    }
    data.update(overrides)
    return EvaluationTask.model_validate(data)


def make_prediction(
    record_id: str,
    *,
    error: str | None = None,
    actual_output: dict[str, Any] | None = None,
    expected_output: dict[str, Any] | None = None,
) -> PredictionRecord:
    """Build a PredictionRecord; succeeds unless `error` is given."""
    if error is None and actual_output is None:
        actual_output = {"label": "a"}
    return PredictionRecord(
        record_id=record_id,
        input={},
        expected_output=expected_output or {"label": "a"},
        actual_output=actual_output,
        error=error,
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
    completed_at: datetime | None = None,
) -> EvaluationSummary:
    """Build a minimal valid EvaluationSummary for regression tests."""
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
        completed_at=completed_at or now,
        duration_seconds=1.0,
    )


def make_result(
    run_id: str,
    *,
    task: EvaluationTask | None = None,
    predictions: list[PredictionRecord] | None = None,
    summary: EvaluationSummary | None = None,
    log_lines: list[str] | None = None,
) -> EvaluationResult:
    """Build a full EvaluationResult with sensible defaults for regression tests."""
    resolved_task = task or make_task()
    resolved_predictions = (
        predictions
        if predictions is not None
        else [make_prediction("rec-1"), make_prediction("rec-2")]
    )
    resolved_summary = summary or make_summary(
        run_id, task_name=resolved_task.task_name, total_records=len(resolved_predictions)
    )
    return EvaluationResult(
        run_id=run_id,
        task=resolved_task,
        predictions=resolved_predictions,
        summary=resolved_summary,
        log_lines=log_lines or ["line"],
    )


def save_run(
    repository: FileSystemArtifactRepository, run_id: str, **kwargs: Any
) -> EvaluationResult:
    """Build and save a run's artifacts, returning the constructed EvaluationResult."""
    result = make_result(run_id, **kwargs)
    repository.save(result)
    return result
