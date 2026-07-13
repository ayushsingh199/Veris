"""Conversions between SQLAlchemy ORM rows and Veris's Pydantic domain models.

Centralized here so every store/adapter reconstructs `EvaluationResult`,
`RunMetadata`, `RegressionResult`, etc. identically — no duplicated
row-to-model logic scattered across `sqlite/*.py`.
"""

from __future__ import annotations

from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import (
    ArtifactManifest,
    EvaluationResult,
    EvaluationSummary,
    MetricResult,
)
from veris.regression.models import RunMetadata
from veris.storage.orm.runs import ArtifactRow, MetricRow, PredictionRow, RunRow


def metric_rows_to_results(rows: list[MetricRow]) -> list[MetricResult]:
    """Convert persisted metric rows back into `MetricResult`s.

    Args:
        rows: The run's `MetricRow`s.

    Returns:
        One `MetricResult` per row.
    """
    return [
        MetricResult(metric_name=row.metric_name, value=row.value, details=row.details)
        for row in rows
    ]


def prediction_rows_to_records(rows: list[PredictionRow]) -> list[PredictionRecord]:
    """Convert persisted prediction rows back into `PredictionRecord`s.

    Args:
        rows: The run's `PredictionRow`s.

    Returns:
        One `PredictionRecord` per row.
    """
    return [
        PredictionRecord(
            record_id=row.record_id,
            input=row.input,
            expected_output=row.expected_output,
            actual_output=row.actual_output,
            error=row.error,
            latency_ms=row.latency_ms,
            input_tokens=row.input_tokens,
            output_tokens=row.output_tokens,
            total_tokens=row.total_tokens,
            estimated_cost=row.estimated_cost,
            timestamp=row.timestamp,
        )
        for row in rows
    ]


def run_row_to_summary(run: RunRow) -> EvaluationSummary:
    """Reconstruct a run's `EvaluationSummary` from its `RunRow` and metrics.

    Args:
        run: The run row, with its `metrics` relationship loaded.

    Returns:
        The reconstructed `EvaluationSummary`.
    """
    return EvaluationSummary(
        run_id=run.run_id,
        task_name=run.task_name,
        total_records=run.total_records,
        successful_predictions=run.successful_predictions,
        failed_predictions=run.failed_predictions,
        metrics=metric_rows_to_results(run.metrics),
        started_at=run.started_at,
        completed_at=run.completed_at,
        duration_seconds=run.duration_seconds,
    )


def run_row_to_task(run: RunRow) -> EvaluationTask:
    """Reconstruct a run's `EvaluationTask` from its `RunRow` and `TaskRow`.

    Args:
        run: The run row, with its `task` relationship loaded and non-None.

    Returns:
        The reconstructed `EvaluationTask`.

    Raises:
        ValueError: If `run.task` was not persisted (a summary-only save).
    """
    if run.task is None:
        raise ValueError(f"Run {run.run_id!r} has no persisted task configuration")
    return EvaluationTask(
        task_name=run.task_name,
        description=run.task.description,
        prompt_version=run.prompt_version,
        dataset_version=run.dataset_version,
        provider=run.provider or "",
        model=run.model or "",
        metrics=run.task.metrics_requested,
        configuration=run.task.configuration,
    )


def run_row_to_result(run: RunRow) -> EvaluationResult:
    """Reconstruct a run's full `EvaluationResult` from its ORM rows.

    Args:
        run: The run row, with `task`, `metrics`, `predictions`, and
            `artifact` relationships loaded.

    Returns:
        The reconstructed `EvaluationResult`.

    Raises:
        ValueError: If the run has no persisted task configuration.
    """
    return EvaluationResult(
        run_id=run.run_id,
        task=run_row_to_task(run),
        predictions=prediction_rows_to_records(run.predictions),
        summary=run_row_to_summary(run),
        log_lines=run.artifact.log_lines if run.artifact is not None else [],
    )


def run_row_to_metadata(run: RunRow, tags: list[str]) -> RunMetadata:
    """Reconstruct a run's `RunMetadata` from its `RunRow` and tags.

    Args:
        run: The run row, with its `metrics` relationship loaded.
        tags: The run's currently assigned tags, sorted.

    Returns:
        The reconstructed `RunMetadata`.
    """
    return RunMetadata(
        run_id=run.run_id,
        task_name=run.task_name,
        model=run.model or "unknown",
        provider=run.provider or "unknown",
        prompt_version=run.prompt_version,
        dataset_version=run.dataset_version,
        started_at=run.started_at,
        completed_at=run.completed_at,
        total_records=run.total_records,
        successful_predictions=run.successful_predictions,
        failed_predictions=run.failed_predictions,
        metric_values={row.metric_name: row.value for row in run.metrics},
        artifact_dir=f"sqlite:{run.run_id}",
        labels=tags,
        schema_version=run.schema_version,
        migration_version=run.migration_version,
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


def run_row_to_manifest(run: RunRow, artifact: ArtifactRow | None) -> ArtifactManifest:
    """Reconstruct a run's `ArtifactManifest` from its `RunRow` and `ArtifactRow`.

    Args:
        run: The run row.
        artifact: The run's `ArtifactRow`, or None if never persisted.

    Returns:
        The reconstructed `ArtifactManifest`.
    """
    files = artifact.files if artifact is not None else {}
    created_at = artifact.created_at if artifact is not None else run.created_at
    return ArtifactManifest(
        run_id=run.run_id,
        artifact_dir=f"sqlite:{run.run_id}",
        files=files,
        created_at=created_at,
    )
