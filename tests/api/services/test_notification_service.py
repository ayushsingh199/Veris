"""Tests for `NotificationService`, against a real `NotificationDispatcher` + `MockChannel`."""

from __future__ import annotations

import pytest

from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.services.notification_service import NotificationService
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dispatcher import NotificationDispatcher


def test_is_configured_false_without_a_dispatcher() -> None:
    """is_configured is False when no dispatcher was provided."""
    assert NotificationService(dispatcher=None).is_configured is False


def test_is_configured_true_with_a_dispatcher() -> None:
    """is_configured is True when a dispatcher was provided."""
    assert NotificationService(dispatcher=NotificationDispatcher([])).is_configured is True


def test_build_test_message_sets_expected_fields() -> None:
    """build_test_message constructs a NotificationMessage with the given fields."""
    service = NotificationService(dispatcher=None)
    message = service.build_test_message(title="Hi", body="There", severity="WARNING")
    assert message.title == "Hi"
    assert message.body == "There"
    assert message.severity == "WARNING"
    assert message.metadata["source"] == "api_test"


async def test_dispatch_raises_without_a_dispatcher() -> None:
    """dispatch raises ServiceUnavailableAPIError when no dispatcher was provided."""
    service = NotificationService(dispatcher=None)
    message = service.build_test_message(title="Hi", body="There", severity="PASS")
    with pytest.raises(ServiceUnavailableAPIError):
        await service.dispatch(message)


async def test_dispatch_sends_through_the_configured_channel() -> None:
    """dispatch fans the message out through every configured channel."""
    channel = MockChannel()
    service = NotificationService(dispatcher=NotificationDispatcher([channel]))
    message = service.build_test_message(title="Hi", body="There", severity="PASS")

    results = await service.dispatch(message)

    assert len(results) == 1
    assert results[0].success is True
    assert channel.sent == [message]
