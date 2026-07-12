"""Tests for `TZDateTime`, the custom column type that guarantees UTC round-tripping."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from veris.storage.orm.base import TZDateTime


def test_process_bind_param_passes_through_none() -> None:
    """Binding None stores None."""
    assert TZDateTime().process_bind_param(None, dialect=object()) is None  # type: ignore[arg-type]


def test_process_bind_param_rejects_naive_datetime() -> None:
    """Binding a naive datetime raises ValueError rather than silently storing wall-clock time."""
    with pytest.raises(ValueError, match="timezone-aware"):
        TZDateTime().process_bind_param(datetime(2026, 1, 1), dialect=object())  # type: ignore[arg-type]


def test_process_bind_param_converts_to_naive_utc() -> None:
    """Binding a tz-aware datetime strips tzinfo after converting to UTC."""
    aware = datetime(2026, 1, 1, 12, tzinfo=UTC)
    bound = TZDateTime().process_bind_param(aware, dialect=object())  # type: ignore[arg-type]
    assert bound is not None
    assert bound.tzinfo is None
    assert bound == datetime(2026, 1, 1, 12)


def test_process_result_value_passes_through_none() -> None:
    """Reading None yields None."""
    assert TZDateTime().process_result_value(None, dialect=object()) is None  # type: ignore[arg-type]


def test_process_result_value_reattaches_utc() -> None:
    """Reading a naive datetime reattaches UTC tzinfo."""
    naive = datetime(2026, 1, 1, 12)
    result = TZDateTime().process_result_value(naive, dialect=object())  # type: ignore[arg-type]
    assert result == datetime(2026, 1, 1, 12, tzinfo=UTC)
