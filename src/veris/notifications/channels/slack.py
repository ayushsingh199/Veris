"""`SlackChannel`: delivers notifications via a Slack Incoming Webhook."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import httpx

from veris.notifications.channel import NotificationChannel
from veris.notifications.channels._http import post_json
from veris.notifications.models import NotificationMessage, NotificationResult

_LOGGER = logging.getLogger(__name__)


class SlackChannel(NotificationChannel):
    """Posts a `NotificationMessage` as Slack Block Kit blocks to an Incoming Webhook URL."""

    name = "slack"

    def __init__(
        self, webhook_url: str, *, timeout: float = 10.0, client: httpx.AsyncClient | None = None
    ) -> None:
        """Initialize the channel.

        Args:
            webhook_url: The Slack Incoming Webhook URL to POST to.
            timeout: Request timeout, in seconds.
            client: An injected `httpx.AsyncClient` (for tests); a
                short-lived client is created and closed per call otherwise.

        Raises:
            ValueError: If `webhook_url` is blank.
        """
        if not webhook_url or not webhook_url.strip():
            raise ValueError("webhook_url must not be blank")
        self._webhook_url = webhook_url
        self._timeout = timeout
        self._client = client

    async def send(self, message: NotificationMessage) -> NotificationResult:
        """POST the message to the configured Slack webhook.

        Args:
            message: The message to send.

        Returns:
            A `NotificationResult`; failures (network errors, non-2xx
            responses) are reported, never raised.
        """
        success, error, response_metadata = await post_json(
            client=self._client,
            url=self._webhook_url,
            payload=_build_slack_payload(message),
            headers={},
            timeout=self._timeout,
        )
        if not success:
            _LOGGER.warning("Slack notification failed: %s", error)
        return NotificationResult(
            channel_name=self.name,
            success=success,
            error=error,
            sent_at=datetime.now(UTC),
            response_metadata=response_metadata,
        )


def _build_slack_payload(message: NotificationMessage) -> dict[str, Any]:
    """Translate a `NotificationMessage` into Slack's Block Kit payload shape.

    Args:
        message: The message to translate.

    Returns:
        A JSON-serializable dict matching Slack's Incoming Webhook payload format.
    """
    blocks: list[dict[str, Any]] = [
        {"type": "header", "text": {"type": "plain_text", "text": message.title}},
        {"type": "section", "text": {"type": "mrkdwn", "text": message.body}},
    ]
    if message.summary_fields:
        fields = [
            {"type": "mrkdwn", "text": f"*{label}:* {value}"}
            for label, value in message.summary_fields.items()
        ]
        blocks.append({"type": "section", "fields": fields})
    if message.links:
        link_text = " | ".join(f"<{url}|{label}>" for label, url in message.links.items())
        blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": link_text}]})
    return {"text": f"[{message.severity}] {message.title}", "blocks": blocks}
