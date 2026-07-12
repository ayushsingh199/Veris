"""Aggregate result models for the generic evaluation engine.

Split from `models.py` (which holds `EvaluationTask` and `PredictionRecord`)
purely to keep individual files small; these models describe the *output*
of a run rather than its *inputs*.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.evaluation.models import EvaluationTask, PredictionRecord


class MetricResult(BaseModel):
    """The result of computing one metric over a run's predictions."""

    model_config = ConfigDict(frozen=True)

    metric_name: str = Field(..., description="The metric's registered name.")
    value: float = Field(..., description="The metric's primary numeric score.")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Additional metric-specific breakdown data."
    )

    @field_validator("metric_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank metric_name.

        Args:
            value: The raw `metric_name` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("metric_name must not be blank")
        return value


class EvaluationSummary(BaseModel):
    """Aggregate statistics and metric results for one completed evaluation run."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="Unique identifier for this run.")
    task_name: str = Field(..., description="The task that was evaluated.")
    total_records: int = Field(..., description="Total dataset records processed.")
    successful_predictions: int = Field(
        ..., description="Predictions that completed without error."
    )
    failed_predictions: int = Field(..., description="Predictions that failed.")
    metrics: list[MetricResult] = Field(..., description="Results for every metric that ran.")
    started_at: datetime = Field(..., description="When the run started.")
    completed_at: datetime = Field(..., description="When the run completed.")
    duration_seconds: float = Field(..., description="Total wall-clock run duration.")

    @field_validator("total_records", "successful_predictions", "failed_predictions")
    @classmethod
    def _reject_negative_count(cls, value: int) -> int:
        """Reject a negative count.

        Args:
            value: The raw count field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError("value must not be negative")
        return value

    @field_validator("duration_seconds")
    @classmethod
    def _reject_negative_duration(cls, value: float) -> float:
        """Reject a negative duration.

        Args:
            value: The raw `duration_seconds` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError("duration_seconds must not be negative")
        return value


class EvaluationResult(BaseModel):
    """The complete in-memory outcome of running an `EvaluationTask`."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="Unique identifier for this run.")
    task: EvaluationTask = Field(..., description="The task configuration that was run.")
    predictions: list[PredictionRecord] = Field(..., description="Every prediction produced.")
    summary: EvaluationSummary = Field(..., description="Aggregate statistics and metric results.")
    log_lines: list[str] = Field(
        default_factory=list, description="Human-readable progress lines from the run."
    )


class ArtifactManifest(BaseModel):
    """Describes what artifact files were written for a run, and where."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="The run these artifacts belong to.")
    artifact_dir: str = Field(..., description="The directory the artifacts were written to.")
    files: dict[str, str] = Field(
        ..., description="Logical name -> filename, e.g. {'predictions': 'predictions.json'}."
    )
    created_at: datetime = Field(..., description="When the manifest was written.")
