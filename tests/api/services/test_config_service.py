"""Tests for `ConfigService`."""

from __future__ import annotations

from veris.api.services.config_service import ConfigService
from veris.cache.memory import MemoryCache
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


def test_get_config_without_a_cache_rebuilds_every_call() -> None:
    """Passing no cache reproduces the pre-Phase-12 behavior: no memoization at all."""
    service = ConfigService(
        auth_mode="none", storage_configured=True, notification_config=NotificationConfig()
    )
    first = service.get_config()
    second = service.get_config()
    assert first == second


def test_get_config_with_a_cache_serves_the_second_call_from_cache() -> None:
    """A cache hit returns an equal snapshot without recomputing it (Phase 12 Part E)."""
    cache = MemoryCache()
    service = ConfigService(
        auth_mode="api_key",
        storage_configured=True,
        notification_config=NotificationConfig(),
        cache=cache,
    )

    first = service.get_config()
    assert cache.get("api:config:snapshot") is not None

    second = service.get_config()
    assert second == first
    assert second.auth_mode == "api_key"
