"""Typed exceptions for the notification platform."""

from __future__ import annotations


class NotificationError(Exception):
    """Base class for all notification platform errors."""


class ChannelNotRegisteredError(NotificationError):
    """Raised when a channel name has no registered `NotificationChannel`."""


class TemplateRenderError(NotificationError):
    """Raised when a `NotificationTemplate` fails to render a message."""
