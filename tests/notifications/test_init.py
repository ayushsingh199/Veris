"""Tests for the top-level `veris.notifications` factories."""

from __future__ import annotations

from veris.notifications import (
    NotificationConfig,
    create_default_alert_policies,
    create_default_dispatcher,
)
from veris.notifications.channels import ConsoleChannel, MockChannel, SlackChannel, WebhookChannel


def test_create_default_alert_policies_returns_all_five() -> None:
    """The factory wires exactly the five built-in policies."""
    policies = create_default_alert_policies()
    assert [p.name for p in policies] == [
        "regression_alert",
        "severity_alert",
        "latency_alert",
        "cost_alert",
        "drift_alert",
    ]


def test_create_default_dispatcher_uses_console_by_default() -> None:
    """With no configuration, only the console channel is wired."""
    dispatcher = create_default_dispatcher(NotificationConfig(_env_file=None))
    assert [type(c) for c in dispatcher._channels] == [ConsoleChannel]


def test_create_default_dispatcher_skips_unconfigured_slack() -> None:
    """Requesting 'slack' without a webhook URL configured silently omits it."""
    config = NotificationConfig(enabled_channels=["console", "slack"])
    dispatcher = create_default_dispatcher(config)
    assert [type(c) for c in dispatcher._channels] == [ConsoleChannel]


def test_create_default_dispatcher_skips_unconfigured_webhook() -> None:
    """Requesting 'webhook' without a URL configured silently omits it."""
    config = NotificationConfig(enabled_channels=["console", "webhook"])
    dispatcher = create_default_dispatcher(config)
    assert [type(c) for c in dispatcher._channels] == [ConsoleChannel]


def test_create_default_dispatcher_wires_slack_and_webhook_when_configured() -> None:
    """With both URLs configured, all four requested channels are wired."""
    config = NotificationConfig(
        enabled_channels=["console", "slack", "webhook", "mock"],
        slack_webhook_url="https://hooks.slack.com/services/x",
        webhook_url="https://example.com/hook",
    )
    dispatcher = create_default_dispatcher(config)
    channel_types = {type(c) for c in dispatcher._channels}
    assert channel_types == {ConsoleChannel, SlackChannel, WebhookChannel, MockChannel}


def test_create_default_dispatcher_skips_unknown_channel_name() -> None:
    """An unrecognized channel name is logged and skipped, not an error."""
    config = NotificationConfig(enabled_channels=["not_a_real_channel"])
    dispatcher = create_default_dispatcher(config)
    assert dispatcher._channels == []
