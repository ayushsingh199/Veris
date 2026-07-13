"""Notification platform configuration, sourced from the environment."""

from __future__ import annotations

import logging

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from veris.regression.severity import list_severities

_LOGGER = logging.getLogger(__name__)


class NotificationConfig(BaseSettings):
    """Settings for the notification platform.

    All variables use the `VERIS_NOTIFICATIONS_` prefix (e.g.
    `VERIS_NOTIFICATIONS_SLACK_WEBHOOK_URL`).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VERIS_NOTIFICATIONS_",
        case_sensitive=False,
        extra="ignore",
    )

    enabled_channels: list[str] = Field(
        default_factory=lambda: ["console"],
        description="Registered channel names to dispatch to, e.g. ['console', 'slack'].",
    )
    slack_webhook_url: str | None = Field(
        default=None, description="Slack Incoming Webhook URL. Required only for SlackChannel."
    )
    webhook_url: str | None = Field(
        default=None, description="Arbitrary POST endpoint URL. Required only for WebhookChannel."
    )
    webhook_headers: dict[str, str] = Field(
        default_factory=dict, description="Extra HTTP headers sent with every WebhookChannel POST."
    )
    request_timeout_seconds: float = Field(
        default=10.0, description="HTTP request timeout for Slack/webhook channels, in seconds."
    )
    min_alert_severity: str = Field(
        default="WARNING",
        description="The minimum severity an AlertDecision must reach to be dispatched.",
    )
    cooldown_minutes: float = Field(
        default=60.0,
        description="Minimum minutes between two notifications sharing the same dedup key.",
    )
    rate_limit_count: int = Field(
        default=10,
        description="Maximum notifications per dedup key within rate_limit_window_minutes.",
    )
    rate_limit_window_minutes: float = Field(
        default=60.0, description="The rolling window, in minutes, rate_limit_count applies to."
    )

    @field_validator("min_alert_severity")
    @classmethod
    def _validate_severity(cls, value: str) -> str:
        """Ensure min_alert_severity is a registered severity name.

        Args:
            value: The raw `min_alert_severity` field value.

        Returns:
            The validated severity name.

        Raises:
            ValueError: If the value is not a registered severity.
        """
        known = list_severities()
        if value not in known:
            raise ValueError(f"min_alert_severity must be one of {known}, got {value!r}")
        return value

    @field_validator("cooldown_minutes", "rate_limit_window_minutes")
    @classmethod
    def _reject_negative_duration(cls, value: float) -> float:
        """Reject a negative duration.

        Args:
            value: The raw duration field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError("duration must not be negative")
        return value

    @field_validator("rate_limit_count")
    @classmethod
    def _reject_non_positive_count(cls, value: int) -> int:
        """Reject a non-positive rate limit count.

        Args:
            value: The raw `rate_limit_count` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is not positive.
        """
        if value < 1:
            raise ValueError("rate_limit_count must be at least 1")
        return value
