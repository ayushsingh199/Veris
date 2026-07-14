"""Regression comparison resource schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MetricDeltaResponse(BaseModel):
    """The change in one metric's value between a baseline and a candidate run."""

    model_config = ConfigDict(frozen=True)

    metric_name: str = Field(..., description="The metric's name.")
    baseline_value: float = Field(..., description="The metric's value in the baseline run.")
    candidate_value: float = Field(..., description="The metric's value in the candidate run.")
    delta: float = Field(..., description="candidate_value - baseline_value.")
    percent_change: float | None = Field(
        default=None, description="delta / baseline_value, or None if baseline_value is 0."
    )


class RegressionSummary(BaseModel):
    """The fields shown for a comparison in a list."""

    model_config = ConfigDict(frozen=True)

    comparison_id: str = Field(..., description="Unique identifier for this persisted comparison.")
    baseline_run_id: str = Field(..., description="The baseline run's id.")
    candidate_run_id: str = Field(..., description="The candidate run's id.")
    task_name: str = Field(..., description="The task both runs belong to.")
    overall_severity: str = Field(..., description="The most severe outcome across all rules.")
    rules_passed: int = Field(..., description="Number of rules that passed.")
    rules_failed: int = Field(..., description="Number of rules that did not pass.")
    overall_regression_score: float = Field(
        ..., description="Fraction of records that newly failed."
    )
    compared_at: datetime = Field(..., description="When the comparison was performed.")


class RegressionDetail(RegressionSummary):
    """Everything shown for a single comparison, including per-metric deltas."""

    metric_deltas: dict[str, MetricDeltaResponse] = Field(
        default_factory=dict, description="metric_name -> delta, for metrics present in both runs."
    )
    new_failures: list[str] = Field(
        default_factory=list,
        description="record_ids that failed in the candidate but not the baseline.",
    )
    resolved_failures: list[str] = Field(
        default_factory=list,
        description="record_ids that failed in the baseline but not the candidate.",
    )
