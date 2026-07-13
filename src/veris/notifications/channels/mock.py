"""`MockChannel`: an in-memory `NotificationChannel` test double."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.notifications.channel import NotificationChannel
from veris.notifications.models import NotificationMessage, NotificationResult

_LOGGER = logging.getLogger(__name__)


class MockChannel(NotificationChannel):
    """Records every sent message in memory. Never touches the network.

    Used throughout `tests/notifications/` in place of `SlackChannel` /
    `WebhookChannel` — no test in this repository ever sends a real
    Slack message.
    """

    name = "mock"

    def __init__(self, *, should_fail: bool = False) -> None:
        """Initialize the channel.

        Args:
            should_fail: If True, every `send()` call returns a failed
                result (and does not append to `sent`) — for testing
                dispatcher failure-isolation behavior.
        """
        self._should_fail = should_fail
        self.sent: list[NotificationMessage] = []

    async def send(self, message: NotificationMessage) -> NotificationResult:
        """Record the message (unless configured to fail) and return immediately.

        Args:
            message: The message to send.

        Returns:
            A successful `NotificationResult`, or a failed one if
            `should_fail` was set.
        """
        if self._should_fail:
            _LOGGER.info("Mock channel simulating failure")
            return NotificationResult(
                channel_name=self.name,
                success=False,
                error="simulated failure",
                sent_at=datetime.now(UTC),
            )
        self.sent.append(message)
        _LOGGER.debug("Mock channel recorded message: title=%r", message.title)
        return NotificationResult(channel_name=self.name, success=True, sent_at=datetime.now(UTC))
