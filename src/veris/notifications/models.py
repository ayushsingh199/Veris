"""Core notification models: `NotificationMessage` and `NotificationResult`.

`NotificationMessage` is deliberately presentation-neutral — title, body,
severity (reusing `veris.regression.severity`'s rank registry, not a new
enum), key/value summary fields, and links. Every `NotificationChannel`
decides how to render these into its own wire format; nothing upstream of
a channel knows what Slack blocks or webhook JSON look like.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.regression.severity import list_severities


def _validate_severity(value: str) -> str:
    """Ensure a severity name is registered.

    Args:
        value: The raw severity field value.

    Returns:
        The validated severity name.

    Raises:
        ValueError: If the value is not a registered severity.
    """
    known = list_severities()
    if value not in known:
        raise ValueError(f"severity must be one of {known}, got {value!r}")
    return value


class NotificationMessage(BaseModel):
    """A channel-agnostic notification, ready for any `NotificationChannel` to render."""

    model_config = ConfigDict(frozen=True)

    title: str = Field(..., description="Short, human-readable headline.")
    body: str = Field(..., description="The message's main text, in plain text or Markdown.")
    severity: str = Field(..., description="A registered severity name, e.g. 'WARNING'.")
    summary_fields: dict[str, str] = Field(
        default_factory=dict, description="Key/value pairs rendered as a compact fact table."
    )
    links: dict[str, str] = Field(
        default_factory=dict, description="Label -> URL, e.g. {'Report': 'https://...'}."
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Free-form context, e.g. run_id, template_name, dedup_key.",
    )
    created_at: datetime = Field(..., description="When this message was constructed.")

    @field_validator("title", "body")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank title or body.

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

    @field_validator("severity")
    @classmethod
    def _validate_severity_field(cls, value: str) -> str:
        """Ensure severity is a registered value.

        Args:
            value: The raw `severity` field value.

        Returns:
            The validated severity name.
        """
        return _validate_severity(value)

    @field_validator("created_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `created_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("created_at must be timezone-aware (include a UTC offset)")
        return value

    @property
    def dedup_key(self) -> str:
        """The key used for cooldown/rate-limit deduplication.

        Returns:
            `metadata["dedup_key"]` if a template set one explicitly,
            otherwise a fallback derived from `title` and `severity`.
        """
        explicit = self.metadata.get("dedup_key")
        if isinstance(explicit, str) and explicit.strip():
            return explicit
        return f"{self.title}:{self.severity}"


class NotificationResult(BaseModel):
    """The outcome of sending one `NotificationMessage` through one channel."""

    model_config = ConfigDict(frozen=True)

    channel_name: str = Field(..., description="The channel that attempted the send.")
    success: bool = Field(..., description="Whether the send succeeded.")
    error: str | None = Field(default=None, description="The failure message, if any.")
    sent_at: datetime = Field(..., description="When the send was attempted.")
    response_metadata: dict[str, Any] = Field(
        default_factory=dict, description="Channel-specific response details, e.g. HTTP status."
    )

    @field_validator("channel_name")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank channel_name.

        Args:
            value: The raw `channel_name` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("channel_name must not be blank")
        return value

    @field_validator("sent_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `sent_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("sent_at must be timezone-aware (include a UTC offset)")
        return value
