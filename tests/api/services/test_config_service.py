"""Tests for `ConfigService`."""

from __future__ import annotations

from veris.api.services.config_service import ConfigService
from veris.notifications.config import NotificationConfig


def test_get_config_reports_sanitized_notification_flags() -> None:
    """slack/webhook configuration is reported as booleans, never the raw URL."""
    notification_config = NotificationConfig(
        enabled_channels=["console", "slack"],
        slack_webhook_url="https://hooks.slack.com/services/secret",
        webhook_url=None,
    )
    service = ConfigService(
        auth_mode="api_key", storage_configured=True, notification_config=notification_config
    )

    snapshot = service.get_config()

    assert snapshot.auth_mode == "api_key"
    assert snapshot.storage_backend_configured is True
    assert snapshot.notifications_enabled_channels == ["console", "slack"]
    assert snapshot.notifications_slack_configured is True
    assert snapshot.notifications_webhook_configured is False


def test_get_config_reports_storage_not_configured() -> None:
    """storage_backend_configured reflects the flag passed in, not a default."""
    service = ConfigService(
        auth_mode="none", storage_configured=False, notification_config=NotificationConfig()
    )
    assert service.get_config().storage_backend_configured is False
