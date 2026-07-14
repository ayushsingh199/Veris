"""`JobStatus` and `Job`: the lifecycle state and unit of work a `JobQueue` schedules."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JobStatus(StrEnum):
    """The lifecycle state of one `Job`."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Job(BaseModel):
    """One unit of background work: a job type, its payload, and its lifecycle state.

    Mutable (`validate_assignment=True`) — a `JobQueue` owns the canonical
    instance and updates it in place as a `Worker` executes it, the same
    pattern `PipelineContext` (Phase 10) uses for its own
    incrementally-built state.
    """

    model_config = ConfigDict(validate_assignment=True)

    job_id: str = Field(..., description="Unique identifier for this job.")
    job_type: str = Field(..., description="The registered handler name this job runs under.")
    payload: dict[str, Any] = Field(
        default_factory=dict, description="Handler-specific input data."
    )
    status: JobStatus = Field(
        default=JobStatus.PENDING, description="The job's current lifecycle state."
    )
    result: Any | None = Field(
        default=None, description="The handler's return value, once status=SUCCEEDED."
    )
    error: str | None = Field(default=None, description="The failure message, once status=FAILED.")
    created_at: datetime = Field(..., description="When this job was enqueued.")
    started_at: datetime | None = Field(
        default=None, description="When a Worker began executing it."
    )
    completed_at: datetime | None = Field(
        default=None, description="When it finished, successfully or not."
    )

    @field_validator("job_id", "job_type")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank job_id or job_type.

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
