"""Tests for `Deduplicator`: cooldown, rate limiting, suppression, grouping."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.notifications.conftest import make_message
from veris.notifications.dedup import Deduplicator


class _FakeClock:
    """A controllable clock for deterministic cooldown/rate-limit tests."""

    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


def test_should_send_true_for_a_fresh_key() -> None:
    """A message with no prior send history is always allowed."""
    dedup = Deduplicator()
    assert dedup.should_send(make_message()) is True


def test_cooldown_suppresses_immediate_repeat() -> None:
    """A second identical message within the cooldown window is suppressed."""
    clock = _FakeClock()
    dedup = Deduplicator(cooldown=timedelta(minutes=30), now=clock)
    message = make_message()

    assert dedup.should_send(message) is True
    dedup.record_sent(message)
    assert dedup.should_send(message) is False


def test_cooldown_allows_send_after_window_elapses() -> None:
    """Once the cooldown window passes, the same key is allowed again."""
    clock = _FakeClock()
    dedup = Deduplicator(cooldown=timedelta(minutes=30), now=clock)
    message = make_message()

    dedup.record_sent(message)
    clock.advance(timedelta(minutes=31))
    assert dedup.should_send(message) is True


def test_different_dedup_keys_do_not_interfere() -> None:
    """Cooldown is scoped per dedup key, not global."""
    dedup = Deduplicator(cooldown=timedelta(hours=1))
    message_a = make_message(metadata={"dedup_key": "a"})
    message_b = make_message(metadata={"dedup_key": "b"})

    dedup.record_sent(message_a)
    assert dedup.should_send(message_a) is False
    assert dedup.should_send(message_b) is True


def test_rate_limit_suppresses_after_count_exceeded() -> None:
    """Once rate_limit_count sends have occurred in the window, further sends are suppressed."""
    clock = _FakeClock()
    dedup = Deduplicator(
        cooldown=timedelta(seconds=0),
        rate_limit_count=3,
        rate_limit_window=timedelta(hours=1),
        now=clock,
    )
    message = make_message()

    for _ in range(3):
        assert dedup.should_send(message) is True
        dedup.record_sent(message)
        clock.advance(timedelta(minutes=1))

    assert dedup.should_send(message) is False


def test_rate_limit_window_expires_old_sends() -> None:
    """Sends older than the rate-limit window no longer count toward the limit."""
    clock = _FakeClock()
    dedup = Deduplicator(
        cooldown=timedelta(seconds=0),
        rate_limit_count=2,
        rate_limit_window=timedelta(hours=1),
        now=clock,
    )
    message = make_message()

    dedup.record_sent(message)
    clock.advance(timedelta(minutes=30))
    dedup.record_sent(message)
    assert dedup.should_send(message) is False

    clock.advance(timedelta(hours=1, minutes=1))
    assert dedup.should_send(message) is True


def test_group_key_uses_task_name_when_present() -> None:
    """group_key clusters messages by task_name when metadata provides one."""
    dedup = Deduplicator()
    message = make_message(metadata={"task_name": "email_classification", "dedup_key": "x"})
    assert dedup.group_key(message) == "email_classification"


def test_group_key_falls_back_to_dedup_key() -> None:
    """Without a task_name, group_key falls back to the message's own dedup key."""
    dedup = Deduplicator()
    message = make_message(title="T", severity="WARNING", metadata={})
    assert dedup.group_key(message) == message.dedup_key
