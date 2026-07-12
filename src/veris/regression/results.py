"""Diff models: what changed between a baseline and a candidate run.

Everything here is computed by `DiffEngine` purely by reading two
`EvaluationResult`s already produced by Phase 5 — nothing is recomputed.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PredictionDeltaStatus = Literal[
    "new_failure", "resolved_failure", "unchanged_failure", "changed_output"
]


class MetricDelta(BaseModel):
    """The change in one metric's value between a baseline and a candidate run."""

    model_config = ConfigDict(frozen=True)

    metric_name: str = Field(..., description="The metric's name.")
    baseline_value: float = Field(..., description="The metric's value in the baseline run.")
    candidate_value: float = Field(..., description="The metric's value in the candidate run.")
    delta: float = Field(..., description="candidate_value - baseline_value.")
    percent_change: float | None = Field(
        default=None, description="delta / baseline_value, or None if baseline_value is 0."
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


class PredictionDelta(BaseModel):
    """How one dataset record's prediction changed between two runs."""

    model_config = ConfigDict(frozen=True)

    record_id: str = Field(..., description="The dataset record's unique identifier.")
    status: PredictionDeltaStatus = Field(..., description="The nature of the change.")
    baseline_error: str | None = Field(
        default=None, description="The baseline run's error, if any."
    )
    candidate_error: str | None = Field(
        default=None, description="The candidate run's error, if any."
    )
    baseline_output: dict[str, Any] | None = Field(
        default=None, description="The baseline run's actual_output, if it succeeded."
    )
    candidate_output: dict[str, Any] | None = Field(
        default=None, description="The candidate run's actual_output, if it succeeded."
    )

    @field_validator("record_id")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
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


class RunComparison(BaseModel):
    """The full diff between a baseline and a candidate run."""

    model_config = ConfigDict(frozen=True)

    baseline_run_id: str = Field(..., description="The baseline run's id.")
    candidate_run_id: str = Field(..., description="The candidate run's id.")
    task_name: str = Field(..., description="The task both runs belong to.")
    metric_deltas: dict[str, MetricDelta] = Field(
        default_factory=dict,
        description="metric_name -> MetricDelta, for metrics present in both runs.",
    )
    new_failures: list[str] = Field(
        default_factory=list,
        description="record_ids that failed in the candidate but not the baseline.",
    )
    resolved_failures: list[str] = Field(
        default_factory=list,
        description="record_ids that failed in the baseline but not the candidate.",
    )
    unchanged_failures: list[str] = Field(
        default_factory=list, description="record_ids that failed in both runs."
    )
    prediction_deltas: list[PredictionDelta] = Field(
        default_factory=list,
        description="Detailed per-record deltas for every non-identical record.",
    )
    overall_regression_score: float = Field(
        ..., description="Fraction of records that newly failed; 0.0 is no regression."
    )

    @field_validator("baseline_run_id", "candidate_run_id", "task_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank identifier field.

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

    @field_validator("overall_regression_score")
    @classmethod
    def _validate_score_range(cls, value: float) -> float:
        """Ensure the regression score is within [0.0, 1.0].

        Args:
            value: The raw `overall_regression_score` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value falls outside `[0.0, 1.0]`.
        """
        if not (0.0 <= value <= 1.0):
            raise ValueError(f"overall_regression_score must be in [0.0, 1.0], got {value}")
        return value
