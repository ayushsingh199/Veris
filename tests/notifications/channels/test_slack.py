"""Tests for `SlackChannel`. Never sends a real Slack message — always a `MockTransport`."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from tests.notifications.conftest import make_message
from veris.notifications.channels.slack import SlackChannel
from veris.notifications.models import NotificationMessage


def test_slack_channel_rejects_blank_webhook_url() -> None:
    """A blank webhook_url is rejected at construction time."""
    with pytest.raises(ValueError, match="blank"):
        SlackChannel("   ")


async def test_slack_channel_posts_block_kit_payload() -> None:
    """send() POSTs a Slack Block Kit payload with title, body, fields, and links."""
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"ok": True})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = SlackChannel("https://hooks.slack.com/services/x", client=client)
    message = make_message(
        title="Regression Detected",
        body="accuracy dropped",
        severity="CRITICAL",
    )

    result = await channel.send(message)

    assert result.success is True
    assert result.channel_name == "slack"
    assert result.response_metadata == {"status_code": 200}
    payload = captured["payload"]
    assert payload["text"] == "[CRITICAL] Regression Detected"
    assert payload["blocks"][0]["text"]["text"] == "Regression Detected"
    assert payload["blocks"][1]["text"]["text"] == "accuracy dropped"


async def test_slack_channel_includes_summary_fields_and_links_as_blocks() -> None:
    """summary_fields and links each become their own Block Kit block."""
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"ok": True})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = SlackChannel("https://hooks.slack.com/services/x", client=client)
    message = NotificationMessage(
        title="T",
        body="B",
        severity="WARNING",
        summary_fields={"Task": "email_classification"},
        links={"Report": "https://example.com/r1"},
        created_at=datetime.now(UTC),
    )
    await channel.send(message)

    blocks = captured["payload"]["blocks"]
    assert any(block.get("fields") for block in blocks)
    assert any(block.get("type") == "context" for block in blocks)


async def test_slack_channel_reports_http_error_status() -> None:
    """A non-2xx response is reported as a failed result with the status code."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="internal error")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = SlackChannel("https://hooks.slack.com/services/x", client=client)

    result = await channel.send(make_message())

    assert result.success is False
    assert result.response_metadata == {"status_code": 500}


async def test_slack_channel_reports_connection_error() -> None:
    """A transport-level connection error is reported, never raised."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = SlackChannel("https://hooks.slack.com/services/x", client=client)

    result = await channel.send(make_message())

    assert result.success is False
    assert "connection refused" in (result.error or "")
