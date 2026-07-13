"""`WebhookChannel`: delivers notifications to an arbitrary POST endpoint."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import httpx

from veris.notifications.channel import NotificationChannel
from veris.notifications.channels._http import post_json
from veris.notifications.models import NotificationMessage, NotificationResult

_LOGGER = logging.getLogger(__name__)


class WebhookChannel(NotificationChannel):
    """Posts the full `NotificationMessage` as JSON to any configured URL.

    Unlike `SlackChannel`, the payload shape is exactly
    `NotificationMessage.model_dump(mode="json")` — no vendor-specific
    reshaping — so any endpoint that accepts JSON can consume it.
    """

    name = "webhook"

    def __init__(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        timeout: float = 10.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        """Initialize the channel.

        Args:
            url: The endpoint URL to POST to.
            headers: Extra HTTP headers to send with every request, e.g.
                an `Authorization` header.
            timeout: Request timeout, in seconds.
            client: An injected `httpx.AsyncClient` (for tests); a
                short-lived client is created and closed per call otherwise.

        Raises:
            ValueError: If `url` is blank.
        """
        if not url or not url.strip():
            raise ValueError("url must not be blank")
        self._url = url
        self._headers = headers or {}
        self._timeout = timeout
        self._client = client

    async def send(self, message: NotificationMessage) -> NotificationResult:
        """POST the message as JSON to the configured URL.

        Args:
            message: The message to send.

        Returns:
            A `NotificationResult`; failures (network errors, non-2xx
            responses) are reported, never raised.
        """
        success, error, response_metadata = await post_json(
            client=self._client,
            url=self._url,
            payload=message.model_dump(mode="json"),
            headers=self._headers,
            timeout=self._timeout,
        )
        if not success:
            _LOGGER.warning("Webhook notification failed: %s", error)
        return NotificationResult(
            channel_name=self.name,
            success=success,
            error=error,
            sent_at=datetime.now(UTC),
            response_metadata=response_metadata,
        )
