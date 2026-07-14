"""Core pipeline models: status, exit codes, and the context/result types every step shares.

`PipelineContext` is deliberately the one mutable (non-frozen) model in
Veris: every other domain model is a fully-formed, immutable input, but a
context is an *accumulator* — each `PipelineStep` reads what earlier steps
produced and attaches its own output, the same way a CI job's environment
grows across steps.
"""

from __future__ import annotations

from datetime import datetime
from enum import IntEnum, StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.evaluation.models import EvaluationTask
from veris.evaluation.results import ArtifactManifest, EvaluationResult
from veris.notifications.models import NotificationResult
from veris.regression.models import RunMetadata
from veris.regression.reports import RegressionResult
from veris.reporting.models import ReportManifest


class PipelineStatus(StrEnum):
    """The outcome of running one `PipelineStep`, a `Pipeline`, or an `EvaluationPipeline`."""

    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    PARTIAL = "partial"
    BLOCKED = "blocked"


class ExitCode(IntEnum):
    """Strongly typed process exit codes a CI runner can branch on (Part F)."""

    SUCCESS = 0
    PIPELINE_FAILED = 1
    REGRESSION_DETECTED = 2
    MERGE_BLOCKED = 3


class PipelineContext(BaseModel):
    """Mutable, incrementally-built state threaded through every `PipelineStep`.

    Constructed once per pipeline invocation with just the identifying
    fields (`task`, `branch`, `commit_sha`, `pr_number`); every other field
    starts `None` (or empty) and is filled in by the step responsible for it.
    """

    model_config = ConfigDict(validate_assignment=True)

    task: EvaluationTask = Field(
        ..., description="The evaluation to run for this pipeline invocation."
    )
    branch: str = Field(..., description="The source branch this pipeline run evaluates.")
    commit_sha: str = Field(..., description="The commit SHA this pipeline run evaluates.")
    pr_number: int | None = Field(
        default=None, description="The pull request number, if this run was triggered by a PR."
    )

    resolved_prompt_version: str | None = Field(
        default=None, description="The prompt version `LoadPromptStep` confirmed is available."
    )
    dataset_record_count: int | None = Field(
        default=None, description="The record count `LoadDatasetStep` confirmed is available."
    )

    evaluation_result: EvaluationResult | None = Field(
        default=None, description="Populated by `EvaluationStep`."
    )
    artifact_manifest: ArtifactManifest | None = Field(
        default=None, description="Populated by `EvaluationStep` from the run's saved artifacts."
    )
    run_metadata: RunMetadata | None = Field(
        default=None,
        description=(
            "Lightweight run metadata. `EvaluationStep` derives an initial value directly "
            "from the run; `PersistenceStep` overwrites it with the authoritative, persisted "
            "version if a `RunStore` is configured."
        ),
    )
    history: list[RunMetadata] = Field(
        default_factory=list,
        description="Prior runs for this task, oldest to newest. Populated by `PersistenceStep`.",
    )
    regression_result: RegressionResult | None = Field(
        default=None, description="Populated by `RegressionStep`, if a baseline was available."
    )

    report_html: str | None = Field(default=None, description="Populated by `ReportingStep`.")
    report_manifest: ReportManifest | None = Field(
        default=None, description="Populated by `ReportingStep`."
    )
    report_url: str | None = Field(
        default=None, description="A link (or local path) to the published report, if any."
    )

    notification_results: list[NotificationResult] = Field(
        default_factory=list, description="Populated by `NotificationStep`."
    )

    @field_validator("branch", "commit_sha")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank branch or commit_sha.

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


class StepResult(BaseModel):
    """The outcome of running one `PipelineStep` within a `Pipeline.run()` call."""

    model_config = ConfigDict(frozen=True)

    step_name: str = Field(..., description="The step's `name`.")
    status: PipelineStatus = Field(
        ..., description="One of SUCCESS, FAILED, or SKIPPED for an individual step."
    )
    started_at: datetime = Field(..., description="When the step started.")
    completed_at: datetime = Field(..., description="When the step finished (or was skipped).")
    error: str | None = Field(default=None, description="The failure message, if status=FAILED.")

    @field_validator("step_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank step_name.

        Args:
            value: The raw `step_name` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("step_name must not be blank")
        return value

    @property
    def duration_seconds(self) -> float:
        """How long the step took to run.

        Returns:
            The elapsed time between `started_at` and `completed_at`, in seconds.
        """
        return (self.completed_at - self.started_at).total_seconds()


class PipelineResult(BaseModel):
    """The complete outcome of one `Pipeline.run()` (or `EvaluationPipeline.run()`) call."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    status: PipelineStatus = Field(..., description="The overall pipeline outcome.")
    exit_code: ExitCode = Field(..., description="The strongly typed process exit code.")
    context: PipelineContext = Field(
        ..., description="The final context, with every step's output attached."
    )
    step_results: list[StepResult] = Field(
        default_factory=list, description="One result per step, in execution order."
    )
    started_at: datetime = Field(..., description="When the pipeline run started.")
    completed_at: datetime = Field(..., description="When the pipeline run finished.")

    @property
    def duration_seconds(self) -> float:
        """How long the whole pipeline run took.

        Returns:
            The elapsed time between `started_at` and `completed_at`, in seconds.
        """
        return (self.completed_at - self.started_at).total_seconds()
