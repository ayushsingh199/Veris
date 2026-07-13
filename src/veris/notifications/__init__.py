"""Notification platform: dispatch, providers, alert policies, drift detection.

`create_default_dispatcher()` and `create_default_alert_policies()` are the
two composition roots — mirroring `create_default_regression_engine()` and
`create_default_run_store()` from earlier phases. Nothing here is
Slack-specific: every provider implements `NotificationChannel`, and
`NotificationConfig.enabled_channels` decides which ones are active.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from veris.notifications.channel import NotificationChannel
from veris.notifications.channels import ConsoleChannel, MockChannel, SlackChannel, WebhookChannel
from veris.notifications.config import NotificationConfig
from veris.notifications.dedup import Deduplicator
from veris.notifications.digest import NotificationDigest, build_digest
from veris.notifications.dispatcher import NotificationDispatcher
from veris.notifications.drift import DriftEngine, DriftResult
from veris.notifications.evaluator import AlertEvaluator
from veris.notifications.exceptions import (
    ChannelNotRegisteredError,
    NotificationError,
    TemplateRenderError,
)
from veris.notifications.models import NotificationMessage, NotificationResult
from veris.notifications.policies import (
    AlertContext,
    AlertDecision,
    AlertPolicy,
    CostAlertPolicy,
    DriftAlertPolicy,
    LatencyAlertPolicy,
    RegressionAlertPolicy,
    SeverityAlertPolicy,
)
from veris.notifications.templates import (
    DailySummaryTemplate,
    EvaluationCompletedTemplate,
    NotificationTemplate,
    RegressionTemplate,
    SlowDriftWarningTemplate,
    SystemErrorTemplate,
)

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "AlertContext",
    "AlertDecision",
    "AlertEvaluator",
    "AlertPolicy",
    "ChannelNotRegisteredError",
    "ConsoleChannel",
    "CostAlertPolicy",
    "DailySummaryTemplate",
    "Deduplicator",
    "DriftAlertPolicy",
    "DriftEngine",
    "DriftResult",
    "EvaluationCompletedTemplate",
    "LatencyAlertPolicy",
    "MockChannel",
    "NotificationChannel",
    "NotificationConfig",
    "NotificationDigest",
    "NotificationDispatcher",
    "NotificationError",
    "NotificationMessage",
    "NotificationResult",
    "NotificationTemplate",
    "RegressionAlertPolicy",
    "RegressionTemplate",
    "SeverityAlertPolicy",
    "SlackChannel",
    "SlowDriftWarningTemplate",
    "SystemErrorTemplate",
    "TemplateRenderError",
    "WebhookChannel",
    "build_digest",
    "create_default_alert_policies",
    "create_default_dispatcher",
]


def create_default_alert_policies() -> list[AlertPolicy]:
    """Compose the five built-in alert policies with their default thresholds.

    Returns:
        `[RegressionAlertPolicy(), SeverityAlertPolicy(), LatencyAlertPolicy(),
        CostAlertPolicy(), DriftAlertPolicy()]`, each independently
        reconfigurable by constructing it directly instead.
    """
    return [
        RegressionAlertPolicy(),
        SeverityAlertPolicy(),
        LatencyAlertPolicy(),
        CostAlertPolicy(),
        DriftAlertPolicy(),
    ]


def create_default_dispatcher(config: NotificationConfig | None = None) -> NotificationDispatcher:
    """Compose a `NotificationDispatcher` from `NotificationConfig.enabled_channels`.

    Args:
        config: The configuration to build channels from. Defaults to
            `NotificationConfig()` (reads `VERIS_NOTIFICATIONS_*` env vars).

    Returns:
        A dispatcher wired with every requested channel that had the
        configuration it needed, and a `Deduplicator` using the
        configured cooldown/rate-limit settings. A channel requested
        without its required configuration (e.g. `'slack'` with no
        `slack_webhook_url`) is logged and skipped, never fatal.
    """
    resolved_config = config or NotificationConfig()
    channels: list[NotificationChannel] = []
    for name in resolved_config.enabled_channels:
        channel = _build_channel(name, resolved_config)
        if channel is not None:
            channels.append(channel)

    deduplicator = Deduplicator(
        cooldown=_minutes(resolved_config.cooldown_minutes),
        rate_limit_count=resolved_config.rate_limit_count,
        rate_limit_window=_minutes(resolved_config.rate_limit_window_minutes),
    )
    _LOGGER.info("Created default dispatcher: channels=%s", [c.name for c in channels])
    return NotificationDispatcher(channels, deduplicator=deduplicator)


def _build_channel(name: str, config: NotificationConfig) -> NotificationChannel | None:
    """Build one named channel from configuration, or None if misconfigured.

    Args:
        name: The requested channel name: `'console'`, `'slack'`, `'webhook'`, or `'mock'`.
        config: The configuration to read channel-specific settings from.

    Returns:
        The constructed channel, or None if `name` is unknown or its
        required configuration is missing.
    """
    if name == "console":
        return ConsoleChannel()
    if name == "mock":
        return MockChannel()
    if name == "slack":
        if not config.slack_webhook_url:
            _LOGGER.warning("Channel 'slack' requested but slack_webhook_url is not configured")
            return None
        return SlackChannel(config.slack_webhook_url, timeout=config.request_timeout_seconds)
    if name == "webhook":
        if not config.webhook_url:
            _LOGGER.warning("Channel 'webhook' requested but webhook_url is not configured")
            return None
        return WebhookChannel(
            config.webhook_url,
            headers=config.webhook_headers,
            timeout=config.request_timeout_seconds,
        )
    _LOGGER.warning("Unknown channel name requested: %s", name)
    return None


def _minutes(value: float) -> timedelta:
    """Convert a minutes value from `NotificationConfig` into a `timedelta`.

    Args:
        value: The duration, in minutes.

    Returns:
        The equivalent `timedelta`.
    """
    return timedelta(minutes=value)
