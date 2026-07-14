"""Tests for `MemoryCache`."""

from __future__ import annotations

import time

import pytest

from veris.cache.memory import MemoryCache


def test_get_returns_none_for_a_missing_key() -> None:
    """A key that was never set is a miss."""
    assert MemoryCache().get("missing") is None


def test_set_then_get_round_trips_a_value() -> None:
    """A value set without a TTL is returned unchanged."""
    cache = MemoryCache()
    cache.set("key", {"a": 1})
    assert cache.get("key") == {"a": 1}


def test_set_overwrites_an_existing_entry() -> None:
    """Setting the same key twice replaces the earlier value."""
    cache = MemoryCache()
    cache.set("key", "first")
    cache.set("key", "second")
    assert cache.get("key") == "second"


def test_delete_removes_an_entry() -> None:
    """A deleted key is a miss afterward."""
    cache = MemoryCache()
    cache.set("key", "value")
    cache.delete("key")
    assert cache.get("key") is None


def test_delete_is_a_no_op_for_a_missing_key() -> None:
    """Deleting a key that was never set does not raise."""
    MemoryCache().delete("missing")


def test_clear_removes_every_entry() -> None:
    """clear() empties the cache regardless of how many entries it holds."""
    cache = MemoryCache()
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()
    assert cache.get("a") is None
    assert cache.get("b") is None


def test_entry_expires_after_its_ttl(monkeypatch: pytest.MonkeyPatch) -> None:
    """An entry is no longer returned once its TTL has elapsed."""
    fake_time = {"now": 1000.0}
    monkeypatch.setattr(time, "monotonic", lambda: fake_time["now"])

    cache = MemoryCache()
    cache.set("key", "value", ttl_seconds=10)
    assert cache.get("key") == "value"

    fake_time["now"] += 11
    assert cache.get("key") is None


def test_entry_survives_within_its_ttl(monkeypatch: pytest.MonkeyPatch) -> None:
    """An entry is still returned before its TTL elapses."""
    fake_time = {"now": 1000.0}
    monkeypatch.setattr(time, "monotonic", lambda: fake_time["now"])

    cache = MemoryCache()
    cache.set("key", "value", ttl_seconds=10)

    fake_time["now"] += 5
    assert cache.get("key") == "value"
