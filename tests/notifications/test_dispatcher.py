"""Tests for `NotificationDispatcher`: routing, multiple channels, failure isolation, dedup gating."""

from __future__ import annotations

from datetime import timedelta

from tests.notifications.conftest import make_message
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dedup import Deduplicator
from veris.notifications.dispatcher import NotificationDispatcher
from veris.notifications.models import NotificationMessage, NotificationResult


async def test_dispatch_sends_to_every_channel() -> None:
    """dispatch() fans one message out to every configured channel."""
    channel_a = MockChannel()
    channel_b = MockChannel()
    dispatcher = NotificationDispatcher([channel_a, channel_b])

    message = make_message()
    results = await dispatcher.dispatch(message)

    assert len(results) == 2
    assert all(result.success for result in results)
    assert channel_a.sent == [message]
    assert channel_b.sent == [message]


async def test_dispatch_isolates_channel_failures() -> None:
    """One channel returning a failed result doesn't prevent others from succeeding."""
    healthy = MockChannel()
    failing = MockChannel(should_fail=True)
    dispatcher = NotificationDispatcher([healthy, failing])

    results = await dispatcher.dispatch(make_message())
    assert any(result.success for result in results)
    assert any(not result.success for result in results)
    assert healthy.sent


async def test_dispatch_isolates_channel_exceptions() -> None:
    """A channel that raises is converted into a failed result, not propagated."""

    class ExplodingChannel(MockChannel):
        name = "exploding"

        async def send(self, message: NotificationMessage) -> NotificationResult:
            raise RuntimeError("boom")

    dispatcher = NotificationDispatcher([ExplodingChannel(), MockChannel()])
    results = await dispatcher.dispatch(make_message())

    exploding_result = next(r for r in results if r.channel_name == "exploding")
    assert exploding_result.success is False
    assert exploding_result.error == "boom"


async def test_dispatch_without_deduplicator_always_sends() -> None:
    """With no deduplicator, repeated identical messages are always sent."""
    channel = MockChannel()
    dispatcher = NotificationDispatcher([channel])

    message = make_message()
    await dispatcher.dispatch(message)
    await dispatcher.dispatch(message)

    assert len(channel.sent) == 2


async def test_dispatch_suppressed_by_deduplicator_returns_empty_and_skips_channels() -> None:
    """A suppressed message returns an empty result list and never reaches any channel."""
    channel = MockChannel()
    dedup = Deduplicator(cooldown=timedelta(hours=1))
    dispatcher = NotificationDispatcher([channel], deduplicator=dedup)

    message = make_message()
    first = await dispatcher.dispatch(message)
    second = await dispatcher.dispatch(message)

    assert len(first) == 1
    assert second == []
    assert len(channel.sent) == 1


async def test_dispatch_with_no_channels_returns_empty_list() -> None:
    """A dispatcher with zero channels still succeeds, sending nothing."""
    dispatcher = NotificationDispatcher([])
    results = await dispatcher.dispatch(make_message())
    assert results == []
