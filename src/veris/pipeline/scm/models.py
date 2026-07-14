"""Core SCM models: `CommitState`, `CheckConclusion`, and `SCMOperationResult`.

Merge blocking is deliberately *not* a distinct `SCMProvider` operation —
it is the natural consequence of a check run's `conclusion` or a commit
status's `state` being set to a failing value, exactly how GitHub (and
GitLab, and Azure DevOps) branch protection actually works. Keeping it
that way is what keeps `SCMProvider` honest for a future non-GitHub provider.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CommitState(StrEnum):
    """The state a commit status check can be set to."""

    PENDING = "pending"
    SUCCESS = "success"
    FAILURE = "failure"
    ERROR = "error"


class CheckConclusion(StrEnum):
    """The conclusion a completed check run can be set to."""

    SUCCESS = "success"
    FAILURE = "failure"
    NEUTRAL = "neutral"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"


class SCMOperationResult(BaseModel):
    """The outcome of one `SCMProvider` operation. Mirrors `NotificationResult`'s shape."""

    model_config = ConfigDict(frozen=True)

    operation: str = Field(..., description="The operation performed, e.g. 'post_pr_comment'.")
    success: bool = Field(..., description="Whether the operation succeeded.")
    error: str | None = Field(default=None, description="The failure message, if any.")
    performed_at: datetime = Field(..., description="When the operation was attempted.")
    response_metadata: dict[str, Any] = Field(
        default_factory=dict, description="Provider-specific response details, e.g. HTTP status."
    )

    @field_validator("operation")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank operation name.

        Args:
            value: The raw `operation` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("operation must not be blank")
        return value

    @field_validator("performed_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `performed_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("performed_at must be timezone-aware (include a UTC offset)")
        return value
