"""Tests for the notification job handler."""

from __future__ import annotations

import pytest

from veris.jobs.handlers import notification as notification_handler
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dispatcher import NotificationDispatcher


async def test_run_notification_job_dispatches_and_reports_success_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A dispatched message reports how many channels succeeded."""
    channel = MockChannel()
    monkeypatch.setattr(
        notification_handler,
        "create_default_dispatcher",
        lambda: NotificationDispatcher([channel]),
    )

    outcome = await notification_handler.run_notification_job(
        {"title": "Regression detected", "body": "accuracy dropped"}
    )

    assert outcome == {"succeeded": 1, "total": 1}
    assert len(channel.sent) == 1
    assert channel.sent[0].title == "Regression detected"


async def test_run_notification_job_defaults_severity_to_warning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without an explicit severity, the message defaults to WARNING."""
    channel = MockChannel()
    monkeypatch.setattr(
        notification_handler,
        "create_default_dispatcher",
        lambda: NotificationDispatcher([channel]),
    )

    await notification_handler.run_notification_job({"title": "t", "body": "b"})

    assert channel.sent[0].severity == "WARNING"


async def test_run_notification_job_raises_key_error_without_a_title() -> None:
    """A payload missing title raises KeyError."""
    with pytest.raises(KeyError):
        await notification_handler.run_notification_job({"body": "b"})
