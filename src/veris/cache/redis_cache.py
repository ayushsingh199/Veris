"""`RedisCache`: a shared, cross-process `Cache` backed by Redis.

A cache is inherently best-effort: any `redis.RedisError` (connection
refused, timeout, ...) is logged and treated as a miss/no-op rather than
propagated, so a Redis outage degrades caching, never the caller's
business logic.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Protocol

import redis

from veris.cache.cache import Cache

_LOGGER = logging.getLogger(__name__)


class _RedisClient(Protocol):
    """The subset of `redis.Redis`'s interface `RedisCache` depends on.

    A `Protocol` (rather than the concrete `redis.Redis` class) so tests
    can inject a lightweight fake client without needing a real Redis
    server, the same duck-typed-port approach used for `LLMClient` and
    `NotificationChannel` elsewhere in this codebase.
    """

    def get(self, name: str) -> Any: ...

    def set(self, name: str, value: Any, ex: int | None = None) -> Any: ...

    def delete(self, name: str) -> Any: ...

    def flushdb(self) -> Any: ...


class RedisCache(Cache):
    """A `Cache` backed by a Redis server, for sharing entries across processes."""

    def __init__(self, redis_url: str, *, client: _RedisClient | None = None) -> None:
        """Initialize the cache.

        Args:
            redis_url: The Redis connection URL, e.g. `redis://localhost:6379/0`.
            client: An injected Redis client, for tests. Defaults to a
                client constructed from `redis_url`.
        """
        self._redis_url = redis_url
        self._client: _RedisClient = client or redis.Redis.from_url(redis_url)

    def get(self, key: str) -> Any | None:
        """Look up a cached value.

        Args:
            key: The cache key.

        Returns:
            The deserialized value, or None if missing or on a Redis failure.
        """
        try:
            raw = self._client.get(key)
        except redis.RedisError:
            _LOGGER.warning("RedisCache.get failed, treating as a miss: key=%s", key)
            return None
        if raw is None:
            return None
        return json.loads(raw)

    def set(self, key: str, value: Any, *, ttl_seconds: float | None = None) -> None:
        """Store a JSON-serialized value, replacing any existing entry for `key`.

        Args:
            key: The cache key.
            value: The value to store. Must be JSON-serializable.
            ttl_seconds: How long the entry stays valid. None means it
                never expires on its own.
        """
        payload = json.dumps(value)
        expire_seconds = int(ttl_seconds) if ttl_seconds is not None else None
        try:
            self._client.set(key, payload, ex=expire_seconds)
        except redis.RedisError:
            _LOGGER.warning("RedisCache.set failed, entry was not cached: key=%s", key)

    def delete(self, key: str) -> None:
        """Remove one entry, if present.

        Args:
            key: The cache key to remove.
        """
        try:
            self._client.delete(key)
        except redis.RedisError:
            _LOGGER.warning("RedisCache.delete failed: key=%s", key)

    def clear(self) -> None:
        """Remove every entry in the currently selected Redis database."""
        try:
            self._client.flushdb()
        except redis.RedisError:
            _LOGGER.warning("RedisCache.clear failed for url=%s", self._redis_url)
