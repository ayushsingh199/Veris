"""`NotificationDispatcher`: fans one message out to every configured channel."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime

from veris.notifications.channel import NotificationChannel
from veris.notifications.dedup import Deduplicator
from veris.notifications.models import NotificationMessage, NotificationResult

_LOGGER = logging.getLogger(__name__)


class NotificationDispatcher:
    """Sends a `NotificationMessage` to every registered `NotificationChannel`."""

    def __init__(
        self, channels: list[NotificationChannel], deduplicator: Deduplicator | None = None
    ) -> None:
        """Initialize the dispatcher.

        Args:
            channels: Every channel to fan a message out to, in order.
            deduplicator: Gates sends by cooldown/rate limit. If None, no
                deduplication is applied — every call to `dispatch()` sends.
        """
        self._channels = channels
        self._deduplicator = deduplicator

    async def dispatch(self, message: NotificationMessage) -> list[NotificationResult]:
        """Send `message` to every channel, isolating each channel's failures.

        Args:
            message: The message to send.

        Returns:
            One `NotificationResult` per channel, in the same order as
            `channels`. An empty list means the message was suppressed by
            the deduplicator — no channel was contacted.
        """
        if self._deduplicator is not None and not self._deduplicator.should_send(message):
            _LOGGER.info("Dispatch suppressed: dedup_key=%s", message.dedup_key)
            return []

        if self._deduplicator is not None:
            self._deduplicator.record_sent(message)

        _LOGGER.info(
            "Dispatching notification: title=%r severity=%s channels=%d",
            message.title,
            message.severity,
            len(self._channels),
        )
        results = await asyncio.gather(
            *(self._send_one(channel, message) for channel in self._channels)
        )
        failed = sum(1 for result in results if not result.success)
        if failed:
            _LOGGER.warning("Dispatch had failures: %d/%d channels failed", failed, len(results))
        return list(results)

    async def _send_one(
        self, channel: NotificationChannel, message: NotificationMessage
    ) -> NotificationResult:
        """Send through a single channel, converting any exception into a failed result.

        Args:
            channel: The channel to send through.
            message: The message to send.

        Returns:
            The channel's own `NotificationResult`, or a synthesized
            failure result if the channel raised instead of returning one.
        """
        try:
            return await channel.send(message)
        except Exception as exc:  # isolate channel failures, never abort the fan-out
            _LOGGER.exception("Channel raised while sending: channel=%s", channel.name)
            return NotificationResult(
                channel_name=channel.name,
                success=False,
                error=str(exc),
                sent_at=datetime.now(UTC),
            )
