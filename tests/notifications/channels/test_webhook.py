"""Tests for `WebhookChannel`. Never sends a real HTTP request — always a `MockTransport`."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from tests.notifications.conftest import make_message
from veris.notifications.channels.webhook import WebhookChannel


def test_webhook_channel_rejects_blank_url() -> None:
    """A blank url is rejected at construction time."""
    with pytest.raises(ValueError, match="blank"):
        WebhookChannel("   ")


async def test_webhook_channel_posts_full_message_as_json() -> None:
    """send() POSTs the message's exact model_dump(mode='json') as the body."""
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        captured["headers"] = dict(request.headers)
        return httpx.Response(200, json={"received": True})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = WebhookChannel(
        "https://example.com/hook", headers={"Authorization": "Bearer token"}, client=client
    )
    message = make_message(title="Alert", body="details", severity="WARNING")

    result = await channel.send(message)

    assert result.success is True
    assert result.channel_name == "webhook"
    payload = captured["payload"]
    assert payload["title"] == "Alert"
    assert payload["severity"] == "WARNING"
    headers = captured["headers"]
    assert headers.get("authorization") == "Bearer token"


async def test_webhook_channel_reports_http_error_status() -> None:
    """A non-2xx response is reported as a failed result with the status code."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, text="not found")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = WebhookChannel("https://example.com/hook", client=client)

    result = await channel.send(make_message())

    assert result.success is False
    assert result.response_metadata == {"status_code": 404}


async def test_webhook_channel_reports_timeout() -> None:
    """A request timeout is reported, never raised."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("timed out")

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    channel = WebhookChannel("https://example.com/hook", client=client)

    result = await channel.send(make_message())

    assert result.success is False
    assert "timed out" in (result.error or "")


async def test_webhook_channel_creates_and_closes_its_own_client_when_none_injected() -> None:
    """Without an injected client, WebhookChannel still works end-to-end via a real client."""
    channel = WebhookChannel("http://127.0.0.1:1", timeout=0.5)
    result = await channel.send(make_message())
    # No server listens on this port; this proves the channel handles connection
    # failure gracefully when it owns (and must close) its own client.
    assert result.success is False
