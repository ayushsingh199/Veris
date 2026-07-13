"""Tests for `NotificationMessage` and `NotificationResult`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from tests.notifications.conftest import make_message
from veris.notifications.models import NotificationMessage, NotificationResult


def test_message_rejects_blank_title_and_body() -> None:
    """title/body must not be blank."""
    with pytest.raises(ValidationError):
        make_message(title="   ")
    with pytest.raises(ValidationError):
        make_message(body="")


def test_message_rejects_unregistered_severity() -> None:
    """severity must be a registered severity name."""
    with pytest.raises(ValidationError):
        make_message(severity="NOT_A_SEVERITY")


def test_message_rejects_naive_created_at() -> None:
    """created_at must be timezone-aware."""
    with pytest.raises(ValidationError):
        NotificationMessage(
            title="t", body="b", severity="WARNING", created_at=datetime(2026, 1, 1)
        )


def test_dedup_key_uses_explicit_metadata_when_present() -> None:
    """An explicit metadata['dedup_key'] takes precedence over the fallback."""
    message = make_message(metadata={"dedup_key": "custom-key"})
    assert message.dedup_key == "custom-key"


def test_dedup_key_falls_back_to_title_and_severity() -> None:
    """Without an explicit dedup_key, title:severity is used."""
    message = make_message(title="Regression Detected", severity="CRITICAL", metadata={})
    assert message.dedup_key == "Regression Detected:CRITICAL"


def test_dedup_key_ignores_blank_explicit_key() -> None:
    """A blank explicit dedup_key falls back rather than being used as-is."""
    message = make_message(title="T", severity="WARNING", metadata={"dedup_key": "   "})
    assert message.dedup_key == "T:WARNING"


def test_result_rejects_blank_channel_name() -> None:
    """channel_name must not be blank."""
    with pytest.raises(ValidationError):
        NotificationResult(channel_name="  ", success=True, sent_at=datetime.now(UTC))


def test_result_rejects_naive_sent_at() -> None:
    """sent_at must be timezone-aware."""
    with pytest.raises(ValidationError):
        NotificationResult(channel_name="console", success=True, sent_at=datetime(2026, 1, 1))
