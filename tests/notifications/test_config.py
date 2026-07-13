"""Tests for `NotificationConfig`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.notifications.config import NotificationConfig


def test_default_config_enables_only_console() -> None:
    """With no environment overrides, only the console channel is enabled by default."""
    config = NotificationConfig(_env_file=None)
    assert config.enabled_channels == ["console"]
    assert config.slack_webhook_url is None
    assert config.min_alert_severity == "WARNING"


def test_config_rejects_unregistered_min_alert_severity() -> None:
    """min_alert_severity must be a registered severity name."""
    with pytest.raises(ValidationError):
        NotificationConfig(min_alert_severity="NOT_A_SEVERITY")


def test_config_rejects_negative_durations() -> None:
    """cooldown_minutes and rate_limit_window_minutes must not be negative."""
    with pytest.raises(ValidationError):
        NotificationConfig(cooldown_minutes=-1.0)
    with pytest.raises(ValidationError):
        NotificationConfig(rate_limit_window_minutes=-1.0)


def test_config_rejects_non_positive_rate_limit_count() -> None:
    """rate_limit_count must be at least 1."""
    with pytest.raises(ValidationError):
        NotificationConfig(rate_limit_count=0)


def test_config_accepts_custom_values() -> None:
    """A fully customized config constructs successfully."""
    config = NotificationConfig(
        enabled_channels=["console", "slack"],
        slack_webhook_url="https://hooks.slack.com/services/x",
        webhook_url="https://example.com/hook",
        webhook_headers={"Authorization": "Bearer token"},
        min_alert_severity="CRITICAL",
        cooldown_minutes=30.0,
        rate_limit_count=5,
        rate_limit_window_minutes=15.0,
    )
    assert config.enabled_channels == ["console", "slack"]
    assert config.webhook_headers == {"Authorization": "Bearer token"}
