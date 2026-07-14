"""Notification test resource schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.regression.severity import list_severities


class NotificationTestRequest(BaseModel):
    """The request body for `POST /api/v1/notifications/test`."""

    model_config = ConfigDict(frozen=True)

    title: str = Field(default="Veris API test notification", description="The message title.")
    body: str = Field(
        default="This is a test notification triggered via the Veris API.",
        description="The message body.",
    )
    severity: str = Field(default="PASS", description="A registered severity name.")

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
    def _validate_severity(cls, value: str) -> str:
        """Ensure severity is a registered value.

        Args:
            value: The raw `severity` field value.

        Returns:
            The validated severity name.

        Raises:
            ValueError: If the value is not a registered severity.
        """
        known = list_severities()
        if value not in known:
            raise ValueError(f"severity must be one of {known}, got {value!r}")
        return value


class NotificationTestResponse(BaseModel):
    """The outcome of queuing a test notification."""

    model_config = ConfigDict(frozen=True)

    queued: bool = Field(..., description="Whether the notification was handed off for delivery.")
    dedup_key: str = Field(..., description="The message's deduplication key.")
    severity: str = Field(..., description="The severity the message was sent with.")
