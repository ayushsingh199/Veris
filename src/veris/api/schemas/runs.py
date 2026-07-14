"""Run resource schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RunSummary(BaseModel):
    """The fields shown for a run in a list. Mirrors `RunMetadata`, not a re-export of it."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="Unique run identifier.")
    task_name: str = Field(..., description="The evaluated task's registered name.")
    model: str = Field(..., description="The model identifier evaluated.")
    provider: str = Field(..., description="The LLM provider used.")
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
    labels: list[str] = Field(default_factory=list, description="Human-assigned labels.")


class RunDetail(RunSummary):
    """Everything shown for a single run, including storage bookkeeping fields."""

    artifact_dir: str = Field(..., description="Where this run's artifacts are stored.")
    prompt_version: str | None = Field(default=None, description="The prompt version used.")
    dataset_version: str | None = Field(default=None, description="The dataset version used.")
    schema_version: int | None = Field(
        default=None, description="The backend's table schema version this run was persisted under."
    )
    created_at: datetime | None = Field(
        default=None, description="When this run's record was first persisted."
    )
    updated_at: datetime | None = Field(
        default=None, description="When this run's record was last modified."
    )


class RunDeleteResponse(BaseModel):
    """The outcome of deleting a run."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="The run that was deleted.")
    deleted: bool = Field(..., description="Always true; a 404 is raised if the run didn't exist.")


class PredictionRecordResponse(BaseModel):
    """One dataset record's prediction, as persisted with the run."""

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
