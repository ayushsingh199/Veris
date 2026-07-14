"""`NotificationService`: application-service wrapper over `NotificationDispatcher`.

Composes the dispatcher exactly as Phase 9 built it — building a test
`NotificationMessage` is plain data construction, not new business logic.
Dispatch is meant to run as a FastAPI background task (Part J): sending a
Slack/webhook message is real network I/O the caller shouldn't have to
wait on.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.notifications.dispatcher import NotificationDispatcher
from veris.notifications.models import NotificationMessage, NotificationResult

_LOGGER = logging.getLogger(__name__)


class NotificationService:
    """Builds and dispatches test notifications through the configured channels."""

    def __init__(self, dispatcher: NotificationDispatcher | None) -> None:
        """Initialize the service.

        Args:
            dispatcher: Fans a message out to every configured channel.
                If None, dispatch is unavailable.
        """
        self._dispatcher = dispatcher

    @property
    def is_configured(self) -> bool:
        """Whether a `NotificationDispatcher` is available.

        Returns:
            True if notifications can be dispatched.
        """
        return self._dispatcher is not None

    def build_test_message(self, *, title: str, body: str, severity: str) -> NotificationMessage:
        """Build a channel-agnostic test notification.

        Args:
            title: The message title.
            body: The message body.
            severity: A registered severity name.

        Returns:
            The constructed `NotificationMessage`, ready to dispatch.
        """
        return NotificationMessage(
            title=title,
            body=body,
            severity=severity,
            metadata={"source": "api_test", "dedup_key": f"api_test:{title}"},
            created_at=datetime.now(UTC),
        )

    async def dispatch(self, message: NotificationMessage) -> list[NotificationResult]:
        """Dispatch a message through every configured channel.

        Args:
            message: The message to send.

        Returns:
            One `NotificationResult` per channel.

        Raises:
            ServiceUnavailableAPIError: If no dispatcher is configured.
        """
        if self._dispatcher is None:
            raise ServiceUnavailableAPIError("No notification channels are configured.")
        _LOGGER.info("Dispatching test notification via API: title=%r", message.title)
        return await self._dispatcher.dispatch(message)
