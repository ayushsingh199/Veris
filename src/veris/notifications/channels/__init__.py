"""Concrete `NotificationChannel` implementations."""

from __future__ import annotations

from veris.notifications.channels.console import ConsoleChannel
from veris.notifications.channels.mock import MockChannel
from veris.notifications.channels.slack import SlackChannel
from veris.notifications.channels.webhook import WebhookChannel

__all__ = ["ConsoleChannel", "MockChannel", "SlackChannel", "WebhookChannel"]
