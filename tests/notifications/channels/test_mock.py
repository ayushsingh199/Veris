"""Tests for `MockChannel`."""

from __future__ import annotations

from tests.notifications.conftest import make_message
from veris.notifications.channels.mock import MockChannel


async def test_mock_channel_records_sent_messages() -> None:
    """send() appends every message to `sent` and reports success."""
    channel = MockChannel()
    message = make_message()

    result = await channel.send(message)

    assert result.success is True
    assert result.channel_name == "mock"
    assert channel.sent == [message]


async def test_mock_channel_can_simulate_failure() -> None:
    """A MockChannel constructed with should_fail=True never records messages."""
    channel = MockChannel(should_fail=True)
    result = await channel.send(make_message())

    assert result.success is False
    assert result.error == "simulated failure"
    assert channel.sent == []
