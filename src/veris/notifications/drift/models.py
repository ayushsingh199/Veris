"""`DriftResult`: the output of `DriftEngine.analyze()`."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

DriftTrend = Literal["improving", "degrading", "stable"]


class DriftResult(BaseModel):
    """A windowed trend analysis for one metric across a task's run history."""

    model_config = ConfigDict(frozen=True)

    metric_name: str = Field(..., description="The metric analyzed, e.g. 'accuracy'.")
    task_name: str = Field(..., description="The task this history belongs to.")
    window_size: int = Field(..., description="How many recent runs each average is computed over.")
    recent_average: float = Field(
        ..., description="The moving average over the most recent window."
    )
    previous_average: float = Field(
        ..., description="The moving average over the window immediately before the recent one."
    )
    percent_change: float | None = Field(
        default=None,
        description="(recent - previous) / previous, or None if previous_average is 0.",
    )
    trend: DriftTrend = Field(
        ..., description="Whether the metric is improving, degrading, or stable."
    )
    is_degrading: bool = Field(
        ...,
        description="True if trend == 'degrading' and the change exceeds the configured threshold.",
    )
    data_points: int = Field(..., description="Total runs the analysis was computed over.")
    evaluated_at: datetime = Field(..., description="When this analysis was performed.")

    @field_validator("metric_name", "task_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank metric_name or task_name.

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

    @field_validator("window_size", "data_points")
    @classmethod
    def _reject_non_positive(cls, value: int) -> int:
        """Reject a non-positive count.

        Args:
            value: The raw count field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is not positive.
        """
        if value < 1:
            raise ValueError("value must be at least 1")
        return value

    @field_validator("evaluated_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `evaluated_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("evaluated_at must be timezone-aware (include a UTC offset)")
        return value
