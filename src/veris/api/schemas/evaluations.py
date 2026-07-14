"""Evaluation resource schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EvaluationRequest(BaseModel):
    """The request body for `POST /api/v1/evaluations`."""

    model_config = ConfigDict(
        frozen=True,
        json_schema_extra={
            "example": {
                "task_name": "email_classification",
                "model": "gpt-4o-mini",
                "provider": "mock",
                "prompt_version": None,
                "dataset_version": None,
                "metrics": ["accuracy", "latency", "cost"],
                "configuration": {},
            }
        },
    )

    task_name: str = Field(
        ..., description="Registered task handler name, e.g. 'email_classification'."
    )
    model: str = Field(..., description="Model identifier to evaluate.")
    provider: str = Field(default="mock", description="Registered LLM provider name.")
    prompt_version: str | None = Field(
        default=None, description="Pinned prompt version, or None for latest."
    )
    dataset_version: str | None = Field(
        default=None, description="Pinned dataset version, or None for all."
    )
    metrics: list[str] = Field(..., description="Registered metric names to compute.")
    configuration: dict[str, Any] = Field(
        default_factory=dict, description="Free-form task/metric-specific configuration."
    )

    @field_validator("task_name", "model")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank task_name or model.

        Args:
            value: The raw field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
        return value

    @field_validator("metrics")
    @classmethod
    def _reject_empty_metrics(cls, value: list[str]) -> list[str]:
        """Reject an empty metrics list.

        Args:
            value: The raw `metrics` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the list is empty.
        """
        if not value:
            raise ValueError("metrics must not be empty")
        return value


class MetricResultResponse(BaseModel):
    """One computed metric's result."""

    model_config = ConfigDict(frozen=True)

    metric_name: str = Field(..., description="The metric's registered name.")
    value: float = Field(..., description="The metric's primary numeric score.")
    details: dict[str, Any] = Field(default_factory=dict, description="Additional breakdown data.")


class EvaluationResponse(BaseModel):
    """The result of running (or having previously run) an evaluation."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="Unique identifier for this run.")
    task_name: str = Field(..., description="The task that was evaluated.")
    total_records: int = Field(..., description="Total dataset records processed.")
    successful_predictions: int = Field(
        ..., description="Predictions that completed without error."
    )
    failed_predictions: int = Field(..., description="Predictions that failed.")
    metrics: list[MetricResultResponse] = Field(
        ..., description="Results for every metric that ran."
    )
    started_at: datetime = Field(..., description="When the run started.")
    completed_at: datetime = Field(..., description="When the run completed.")
    duration_seconds: float = Field(..., description="Total wall-clock run duration.")
