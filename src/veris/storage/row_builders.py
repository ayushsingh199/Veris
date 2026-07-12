"""Conversions from Veris's Pydantic domain models into unsaved SQLAlchemy ORM rows.

The write-direction counterpart to `mappers.py` (which reads rows back
into Pydantic models) — kept in a separate file so each stays small and
each direction of conversion is easy to audit independently.
"""

from __future__ import annotations

from datetime import datetime

from veris.evaluation.results import EvaluationResult, EvaluationSummary, MetricResult
from veris.storage.orm.runs import ArtifactRow, MetricRow, PredictionRow, RunRow, TaskRow

_ARTIFACT_FILES = {
    "predictions": "predictions",
    "metrics": "metrics",
    "summary": "runs",
    "metadata": "tasks",
    "logs": "artifacts",
}


def build_run_row(
    result: EvaluationResult,
    *,
    schema_version: int,
    migration_version: int,
    now: datetime,
) -> RunRow:
    """Build a fully populated, unsaved `RunRow` from a complete `EvaluationResult`.

    Args:
        result: The evaluation result to persist.
        schema_version: The table schema version to stamp onto this run.
        migration_version: The data migration version to stamp onto this run.
        now: The timestamp to use for `created_at` and `updated_at`.

    Returns:
        A `RunRow` with `task`, `metrics`, `predictions`, and `artifact`
        relationships populated, ready to `session.add()`.
    """
    task = result.task
    summary = result.summary
    return RunRow(
        run_id=result.run_id,
        task_name=task.task_name,
        model=task.model,
        provider=task.provider,
        prompt_version=task.prompt_version,
        dataset_version=task.dataset_version,
        total_records=summary.total_records,
        successful_predictions=summary.successful_predictions,
        failed_predictions=summary.failed_predictions,
        started_at=summary.started_at,
        completed_at=summary.completed_at,
        duration_seconds=summary.duration_seconds,
        schema_version=schema_version,
        migration_version=migration_version,
        created_at=now,
        updated_at=now,
        task=TaskRow(
            description=task.description,
            configuration=task.configuration,
            metrics_requested=task.metrics,
        ),
        metrics=build_metric_rows(summary.metrics),
        predictions=[
            PredictionRow(
                record_id=p.record_id,
                input=p.input,
                expected_output=p.expected_output,
                actual_output=p.actual_output,
                error=p.error,
                latency_ms=p.latency_ms,
                input_tokens=p.input_tokens,
                output_tokens=p.output_tokens,
                total_tokens=p.total_tokens,
                estimated_cost=p.estimated_cost,
                timestamp=p.timestamp,
            )
            for p in result.predictions
        ],
        artifact=ArtifactRow(
            artifact_dir=f"sqlite:{result.run_id}",
            files=dict(_ARTIFACT_FILES),
            log_lines=result.log_lines,
            created_at=now,
        ),
    )


def build_summary_only_row(
    summary: EvaluationSummary,
    *,
    schema_version: int,
    migration_version: int,
    now: datetime,
) -> RunRow:
    """Build an unsaved `RunRow` from a bare `EvaluationSummary` (no task/predictions).

    Used by the legacy `RunRepository` adapter, whose interface only ever
    receives a summary — task configuration and predictions are left unset.

    Args:
        summary: The evaluation summary to persist.
        schema_version: The table schema version to stamp onto this run.
        migration_version: The data migration version to stamp onto this run.
        now: The timestamp to use for `created_at` and `updated_at`.

    Returns:
        A `RunRow` with only `metrics` populated, ready to `session.add()`.
    """
    return RunRow(
        run_id=summary.run_id,
        task_name=summary.task_name,
        total_records=summary.total_records,
        successful_predictions=summary.successful_predictions,
        failed_predictions=summary.failed_predictions,
        started_at=summary.started_at,
        completed_at=summary.completed_at,
        duration_seconds=summary.duration_seconds,
        schema_version=schema_version,
        migration_version=migration_version,
        created_at=now,
        updated_at=now,
        metrics=build_metric_rows(summary.metrics),
    )


def build_metric_rows(metrics: list[MetricResult]) -> list[MetricRow]:
    """Build unsaved `MetricRow`s from a list of `MetricResult`s.

    Args:
        metrics: The metric results to convert.

    Returns:
        One `MetricRow` per result.
    """
    return [MetricRow(metric_name=m.metric_name, value=m.value, details=m.details) for m in metrics]
