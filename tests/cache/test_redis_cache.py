"""Tests for `RedisCache`, using an injected fake client (no real Redis server needed)."""

from __future__ import annotations

import json
from typing import Any

import pytest
import redis

from veris.cache.redis_cache import RedisCache


class FakeRedisClient:
    """A minimal in-memory stand-in for `redis.Redis`'s methods `RedisCache` uses."""

    def __init__(self) -> None:
        self.store: dict[str, bytes] = {}
        self.set_calls: list[tuple[str, str, int | None]] = []

    def get(self, key: str) -> bytes | None:
        return self.store.get(key)

    def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.set_calls.append((key, value, ex))
        self.store[key] = value.encode("utf-8")

    def delete(self, key: str) -> None:
        self.store.pop(key, None)

    def flushdb(self) -> None:
        self.store.clear()


class RaisingRedisClient:
    """A fake client whose every method raises `redis.RedisError`."""

    def get(self, key: str) -> bytes | None:
        raise redis.RedisError("connection refused")

    def set(self, key: str, value: str, ex: int | None = None) -> None:
        raise redis.RedisError("connection refused")

    def delete(self, key: str) -> None:
        raise redis.RedisError("connection refused")

    def flushdb(self) -> None:
        raise redis.RedisError("connection refused")


@pytest.fixture
def fake_client() -> FakeRedisClient:
    """A fresh `FakeRedisClient`."""
    return FakeRedisClient()


def test_get_returns_none_for_a_missing_key(fake_client: FakeRedisClient) -> None:
    """A key never set is a miss."""
    cache = RedisCache("redis://localhost:6379/0", client=fake_client)
    assert cache.get("missing") is None


def test_set_then_get_round_trips_a_json_serializable_value(fake_client: FakeRedisClient) -> None:
    """A value is JSON-serialized on write and deserialized on read."""
    cache = RedisCache("redis://localhost:6379/0", client=fake_client)
    cache.set("key", {"a": 1, "b": [1, 2, 3]})
    assert cache.get("key") == {"a": 1, "b": [1, 2, 3]}


def test_set_passes_the_ttl_as_an_integer_expire_seconds(fake_client: FakeRedisClient) -> None:
    """A float ttl_seconds is truncated to an int for Redis's EX option."""
    cache = RedisCache("redis://localhost:6379/0", client=fake_client)
    cache.set("key", "value", ttl_seconds=30.7)
    assert fake_client.set_calls == [("key", json.dumps("value"), 30)]


def test_set_without_a_ttl_never_expires(fake_client: FakeRedisClient) -> None:
    """Omitting ttl_seconds passes ex=None (no expiry) to the client."""
    cache = RedisCache("redis://localhost:6379/0", client=fake_client)
    cache.set("key", "value")
    assert fake_client.set_calls == [("key", json.dumps("value"), None)]


def test_delete_removes_an_entry(fake_client: FakeRedisClient) -> None:
    """A deleted key is a miss afterward."""
    cache = RedisCache("redis://localhost:6379/0", client=fake_client)
    cache.set("key", "value")
    cache.delete("key")
    assert cache.get("key") is None


def test_clear_flushes_the_database(fake_client: FakeRedisClient) -> None:
    """clear() empties every entry via flushdb()."""
    cache = RedisCache("redis://localhost:6379/0", client=fake_client)
    cache.set("a", 1)
    cache.clear()
    assert cache.get("a") is None


def test_get_degrades_to_a_miss_on_redis_error() -> None:
    """A Redis outage during get() is logged and treated as a miss, never raised."""
    cache = RedisCache("redis://localhost:6379/0", client=RaisingRedisClient())
    assert cache.get("key") is None


def test_set_degrades_to_a_no_op_on_redis_error() -> None:
    """A Redis outage during set() is logged and swallowed, never raised."""
    cache = RedisCache("redis://localhost:6379/0", client=RaisingRedisClient())
    cache.set("key", "value")


def test_delete_degrades_to_a_no_op_on_redis_error() -> None:
    """A Redis outage during delete() is logged and swallowed, never raised."""
    cache = RedisCache("redis://localhost:6379/0", client=RaisingRedisClient())
    cache.delete("key")


def test_clear_degrades_to_a_no_op_on_redis_error() -> None:
    """A Redis outage during clear() is logged and swallowed, never raised."""
    cache = RedisCache("redis://localhost:6379/0", client=RaisingRedisClient())
    cache.clear()


def test_default_client_is_constructed_from_the_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without an injected client, RedisCache builds one via `Redis.from_url`."""
    captured: dict[str, Any] = {}

    class _StubClient:
        pass

    def _fake_from_url(url: str) -> _StubClient:
        captured["url"] = url
        return _StubClient()

    monkeypatch.setattr(redis.Redis, "from_url", staticmethod(_fake_from_url))
    RedisCache("redis://example:6379/1")
    assert captured["url"] == "redis://example:6379/1"
