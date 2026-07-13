"""`ConsoleChannel`: prints a notification to a stream. Zero configuration, zero deps."""

from __future__ import annotations

import logging
import sys
from datetime import UTC, datetime
from typing import TextIO

from veris.notifications.channel import NotificationChannel
from veris.notifications.models import NotificationMessage, NotificationResult

_LOGGER = logging.getLogger(__name__)


class ConsoleChannel(NotificationChannel):
    """Writes a formatted notification to a text stream (stdout by default)."""

    name = "console"

    def __init__(self, *, stream: TextIO | None = None) -> None:
        """Initialize the channel.

        Args:
            stream: The stream to write to. Defaults to `sys.stdout`.
        """
        self._stream = stream if stream is not None else sys.stdout

    async def send(self, message: NotificationMessage) -> NotificationResult:
        """Write the message to the configured stream.

        Args:
            message: The message to send.

        Returns:
            A `NotificationResult`; failure only if the stream write itself raises.
        """
        try:
            self._stream.write(self._format(message))
            self._stream.flush()
        except OSError as exc:
            _LOGGER.exception("Console channel failed to write")
            return NotificationResult(
                channel_name=self.name, success=False, error=str(exc), sent_at=datetime.now(UTC)
            )
        return NotificationResult(channel_name=self.name, success=True, sent_at=datetime.now(UTC))

    def _format(self, message: NotificationMessage) -> str:
        """Render a message as human-readable plain text.

        Args:
            message: The message to format.

        Returns:
            A multi-line string ending in a newline.
        """
        lines = [f"[{message.severity}] {message.title}", message.body]
        for label, value in message.summary_fields.items():
            lines.append(f"  {label}: {value}")
        for label, url in message.links.items():
            lines.append(f"  {label}: {url}")
        return "\n".join(lines) + "\n"
