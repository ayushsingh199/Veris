"""Tests for `ConsoleChannel`."""

from __future__ import annotations

import io
from datetime import UTC, datetime

from tests.notifications.conftest import make_message
from veris.notifications.channels.console import ConsoleChannel
from veris.notifications.models import NotificationMessage


async def test_console_channel_writes_formatted_message() -> None:
    """send() writes the title, body, and severity to the stream."""
    stream = io.StringIO()
    channel = ConsoleChannel(stream=stream)
    message = make_message(title="Hello", body="World", severity="CRITICAL")

    result = await channel.send(message)

    assert result.success is True
    assert result.channel_name == "console"
    output = stream.getvalue()
    assert "[CRITICAL] Hello" in output
    assert "World" in output


async def test_console_channel_includes_summary_fields_and_links() -> None:
    """send() renders summary_fields and links as indented lines."""
    stream = io.StringIO()
    channel = ConsoleChannel(stream=stream)
    message = NotificationMessage(
        title="T",
        body="B",
        severity="WARNING",
        summary_fields={"Task": "email_classification"},
        links={"Report": "https://example.com"},
        created_at=datetime.now(UTC),
    )
    await channel.send(message)
    output = stream.getvalue()
    assert "Task: email_classification" in output
    assert "Report: https://example.com" in output


async def test_console_channel_reports_failure_on_write_error() -> None:
    """A stream that raises OSError on write() is reported as a failed result."""

    class _BrokenStream(io.StringIO):
        def write(self, value: str) -> int:
            raise OSError("disk full")

    channel = ConsoleChannel(stream=_BrokenStream())
    result = await channel.send(make_message())
    assert result.success is False
    assert result.error == "disk full"
