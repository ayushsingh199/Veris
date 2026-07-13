"""Run history domain models.

`RunMetadata` is deliberately *derived* from Phase 5 artifacts (task +
summary), never separately saved — this is what makes "loading run history
independently from evaluation execution" true: `EvaluationRunner` never
needs to know history exists.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RunMetadata(BaseModel):
    """A lightweight, queryable summary of one evaluation run.

    Enough information to participate in baseline resolution and
    comparisons without re-reading the run's full predictions.
    """

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="Unique run identifier.")
    task_name: str = Field(..., description="The evaluated task's registered name.")
    model: str = Field(..., description="The model identifier evaluated.")
    provider: str = Field(..., description="The LLM provider used.")
    prompt_version: str | None = Field(
        default=None, description="The requested prompt version (None meant 'latest' at run time)."
    )
    dataset_version: str | None = Field(
        default=None, description="The requested dataset version (None meant 'all' at run time)."
    )
    started_at: datetime = Field(..., description="When the run started.")
    completed_at: datetime = Field(..., description="When the run completed.")
    total_records: int = Field(..., description="Total dataset records processed.")
    successful_predictions: int = Field(
        ..., description="Predictions that completed without error."
    )
    failed_predictions: int = Field(..., description="Predictions that failed.")
    metric_values: dict[str, float] = Field(
        default_factory=dict, description="metric_name -> value, from the run's computed metrics."
    )
    artifact_dir: str = Field(..., description="Directory the run's artifacts are stored in.")
    labels: list[str] = Field(
        default_factory=list, description="Human-assigned labels, e.g. 'baseline', 'release-1.2'."
    )
    schema_version: int | None = Field(
        default=None,
        description="The backend's table schema version this run was persisted under, if known.",
    )
    migration_version: int | None = Field(
        default=None,
        description="The backend's data migration version this run was persisted under, if known.",
    )
    created_at: datetime | None = Field(
        default=None, description="When this run's record was first persisted, if known."
    )
    updated_at: datetime | None = Field(
        default=None, description="When this run's record was last modified, if known."
    )

    @field_validator("run_id", "task_name", "model", "provider", "artifact_dir")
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

    @field_validator("total_records", "successful_predictions", "failed_predictions")
    @classmethod
    def _reject_negative(cls, value: int) -> int:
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

    @property
    def is_fully_successful(self) -> bool:
        """Whether every prediction in this run succeeded.

        Returns:
            True if `failed_predictions` is zero and the run processed at
            least one record.
        """
        return self.failed_predictions == 0 and self.total_records > 0


class RunHistory(BaseModel):
    """A chronologically ordered collection of runs for one task."""

    model_config = ConfigDict(frozen=True)

    task_name: str = Field(..., description="The task these runs belong to.")
    runs: list[RunMetadata] = Field(
        default_factory=list, description="Runs ordered from oldest to newest."
    )

    @field_validator("task_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank task_name.

        Args:
            value: The raw `task_name` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("task_name must not be blank")
        return value

    def __len__(self) -> int:
        """Return the number of runs in this history."""
        return len(self.runs)


class BaselineReference(BaseModel):
    """Explains how a baseline run was chosen, for traceability."""

    model_config = ConfigDict(frozen=True)

    strategy_name: str = Field(
        ..., description="The BaselineStrategy that resolved this reference."
    )
    resolved_run_id: str = Field(..., description="The run id chosen as the baseline.")
    resolved_at: datetime = Field(..., description="When resolution happened.")
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Strategy-specific context, e.g. which label or metric was used.",
    )

    @field_validator("strategy_name", "resolved_run_id")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank strategy_name or resolved_run_id.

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
