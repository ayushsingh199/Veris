"""Domain models for the generic evaluation engine.

Nothing here is specific to email classification or any other task type —
`input` / `expected_output` / `actual_output` are deliberately generic
dicts so the same models work for SQL generation, RAG, code generation, or
any future LLM task.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EvaluationTask(BaseModel):
    """Configuration for one evaluation run: what to test and how to score it."""

    model_config = ConfigDict(frozen=True)

    task_name: str = Field(
        ..., description="Registered task handler name, e.g. 'email_classification'."
    )
    description: str = Field(..., description="Human-readable description of this evaluation.")
    prompt_version: str | None = Field(
        default=None, description="Pinned prompt version, e.g. 'v1'. None means 'use latest'."
    )
    dataset_version: str | None = Field(
        default=None, description="Pinned dataset version, e.g. 'v1'. None means 'use all'."
    )
    provider: str = Field(default="mock", description="Registered LLM provider name.")
    model: str = Field(..., description="Model identifier to evaluate.")
    metrics: list[str] = Field(..., description="Registered metric names to compute.")
    configuration: dict[str, Any] = Field(
        default_factory=dict, description="Free-form task/metric-specific configuration."
    )

    @field_validator("task_name", "description", "provider", "model")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject required text fields that are empty or whitespace-only.

        Args:
            value: The raw field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
        return value

    @field_validator("metrics")
    @classmethod
    def _validate_metrics(cls, value: list[str]) -> list[str]:
        """Ensure at least one metric is configured, with no blanks or duplicates.

        Args:
            value: The raw `metrics` field value.

        Returns:
            The validated metric name list.

        Raises:
            ValueError: If the list is empty, contains a blank name, or has duplicates.
        """
        if not value:
            raise ValueError("metrics must not be empty")
        if any(not name.strip() for name in value):
            raise ValueError("metric names must not be blank")
        if len(value) != len(set(value)):
            raise ValueError(f"metrics must not contain duplicates, got {value}")
        return value


class PredictionRecord(BaseModel):
    """The result of running one dataset record through the model under test."""

    model_config = ConfigDict(frozen=True)

    record_id: str = Field(..., description="The dataset record's unique identifier.")
    input: dict[str, Any] = Field(..., description="The raw dataset record, for traceability.")
    expected_output: dict[str, Any] = Field(..., description="Ground-truth output fields.")
    actual_output: dict[str, Any] | None = Field(
        default=None, description="The model's parsed output fields, if the prediction succeeded."
    )
    error: str | None = Field(
        default=None, description="Failure message, if the prediction failed."
    )
    latency_ms: float | None = Field(default=None, description="Request latency in milliseconds.")
    input_tokens: int | None = Field(default=None, description="Prompt tokens consumed.")
    output_tokens: int | None = Field(default=None, description="Completion tokens generated.")
    total_tokens: int | None = Field(default=None, description="input_tokens + output_tokens.")
    estimated_cost: float | None = Field(default=None, description="Estimated cost in USD.")
    timestamp: datetime = Field(..., description="Timezone-aware time the prediction completed.")

    @field_validator("record_id")
    @classmethod
    def _reject_blank_id(cls, value: str) -> str:
        """Reject a blank record_id.

        Args:
            value: The raw `record_id` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("record_id must not be blank")
        return value

    @field_validator("timestamp")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `timestamp` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("timestamp must be timezone-aware (include a UTC offset)")
        return value

    @model_validator(mode="after")
    def _validate_success_xor_error(self) -> PredictionRecord:
        """Ensure a prediction is either a success (actual_output) or a failure (error), not both/neither.

        Returns:
            This instance, unmodified.

        Raises:
            ValueError: If both or neither of `actual_output`/`error` are set.
        """
        has_output = self.actual_output is not None
        has_error = self.error is not None
        if has_output == has_error:
            raise ValueError("exactly one of actual_output or error must be set")
        return self
