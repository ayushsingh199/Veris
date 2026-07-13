"""`Deduplicator`: cooldown windows, duplicate suppression, and rate limiting.

Keyed off `NotificationMessage.dedup_key` (a template-supplied stable key,
falling back to `title:severity`). Purely in-memory, single-process state
— there is no persisted notification history table, matching the rest of
`veris.notifications` staying decoupled from any specific storage backend.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from veris.notifications.models import NotificationMessage

_LOGGER = logging.getLogger(__name__)


class Deduplicator:
    """Decides whether a message should be sent, or suppressed as spam."""

    def __init__(
        self,
        *,
        cooldown: timedelta = timedelta(hours=1),
        rate_limit_count: int = 10,
        rate_limit_window: timedelta = timedelta(hours=1),
        now: Callable[[], datetime] | None = None,
    ) -> None:
        """Initialize the deduplicator.

        Args:
            cooldown: Minimum time between two sends sharing the same dedup key.
            rate_limit_count: Maximum sends per dedup key within `rate_limit_window`.
            rate_limit_window: The rolling window `rate_limit_count` applies to.
            now: Clock override for testing. Defaults to `datetime.now(UTC)`.
        """
        self._cooldown = cooldown
        self._rate_limit_count = rate_limit_count
        self._rate_limit_window = rate_limit_window
        self._now = now or (lambda: datetime.now(UTC))
        self._last_sent: dict[str, datetime] = {}
        self._send_history: dict[str, list[datetime]] = defaultdict(list)

    def should_send(self, message: NotificationMessage) -> bool:
        """Decide whether `message` should be sent, or suppressed.

        Args:
            message: The candidate message.

        Returns:
            True if the message is outside its cooldown window and under
            its rate limit; False if it should be suppressed as a
            duplicate or spam.
        """
        key = message.dedup_key
        now = self._now()

        last_sent = self._last_sent.get(key)
        if last_sent is not None and now - last_sent < self._cooldown:
            _LOGGER.info("Suppressed by cooldown: dedup_key=%s", key)
            return False

        recent_sends = self._recent_sends(key, now)
        if len(recent_sends) >= self._rate_limit_count:
            _LOGGER.info("Suppressed by rate limit: dedup_key=%s count=%d", key, len(recent_sends))
            return False

        return True

    def record_sent(self, message: NotificationMessage) -> None:
        """Record that `message` was sent, for future cooldown/rate-limit checks.

        Args:
            message: The message that was just sent.
        """
        key = message.dedup_key
        now = self._now()
        self._last_sent[key] = now
        self._send_history[key] = [*self._recent_sends(key, now), now]
        _LOGGER.debug("Recorded send: dedup_key=%s", key)

    def group_key(self, message: NotificationMessage) -> str:
        """Return the key used to cluster related messages for digesting.

        Args:
            message: The message to compute a grouping key for.

        Returns:
            `metadata["task_name"]` if present, otherwise the message's
            own dedup key — messages for the same task naturally group
            together for a periodic digest.
        """
        task_name = message.metadata.get("task_name")
        if isinstance(task_name, str) and task_name.strip():
            return task_name
        return message.dedup_key

    def _recent_sends(self, key: str, now: datetime) -> list[datetime]:
        """Return timestamps for `key` still within the rate-limit window.

        Args:
            key: The dedup key to look up.
            now: The current time.

        Returns:
            Send timestamps within `rate_limit_window` of `now`, oldest first.
        """
        cutoff = now - self._rate_limit_window
        return [sent_at for sent_at in self._send_history.get(key, []) if sent_at >= cutoff]
