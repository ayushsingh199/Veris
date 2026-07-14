"""CI/CD pipeline resource schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PipelineRunRequest(BaseModel):
    """The request body for `POST /api/v1/pipeline/run`."""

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
                "branch": "feature/new-prompt",
                "commit_sha": "abc1234",
                "pr_number": 42,
            }
        },
    )

    task_name: str = Field(..., description="Registered task handler name.")
    model: str = Field(..., description="Model identifier to evaluate.")
    provider: str = Field(default="mock", description="Registered LLM provider name.")
    prompt_version: str | None = Field(
        default=None, description="Pinned prompt version, or None for latest."
    )
    dataset_version: str | None = Field(
        default=None, description="Pinned dataset version, or None for all."
    )
    metrics: list[str] = Field(..., description="Registered metric names to compute.")
    branch: str = Field(..., description="The branch this pipeline run evaluates.")
    commit_sha: str = Field(..., description="The commit SHA this pipeline run evaluates.")
    pr_number: int | None = Field(default=None, description="The pull request number, if any.")

    @field_validator("task_name", "model", "branch", "commit_sha")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank required text field.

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


class PipelineRunResponse(BaseModel):
    """The immediate acknowledgment that a pipeline run was queued.

    The pipeline itself runs as a background task (Part J) — its full
    persistence/reporting/notification steps run after this response is
    sent, so the caller polls `GET /api/v1/runs` for the resulting run.
    """

    model_config = ConfigDict(frozen=True)

    queued: bool = Field(..., description="Whether the pipeline run was accepted and scheduled.")
    branch: str = Field(..., description="The branch this run evaluates.")
    commit_sha: str = Field(..., description="The commit SHA this run evaluates.")
    task_name: str = Field(..., description="The task this run evaluates.")
    message: str = Field(..., description="Where/how to check on the outcome.")
