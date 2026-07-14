"""`MemoryCache`: an in-process `Cache`, the zero-config default backend."""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

from veris.cache.cache import Cache

_LOGGER = logging.getLogger(__name__)


class MemoryCache(Cache):
    """A thread-safe, in-process cache. Contents are lost when the process exits."""

    def __init__(self) -> None:
        """Initialize an empty cache."""
        self._entries: dict[str, tuple[Any, float | None]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Any | None:
        """Look up a cached value, evicting it first if it has expired.

        Args:
            key: The cache key.

        Returns:
            The cached value, or None if missing or expired.
        """
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            value, expires_at = entry
            if expires_at is not None and time.monotonic() >= expires_at:
                del self._entries[key]
                return None
            return value

    def set(self, key: str, value: Any, *, ttl_seconds: float | None = None) -> None:
        """Store a value, replacing any existing entry for `key`.

        Args:
            key: The cache key.
            value: The value to store.
            ttl_seconds: How long the entry stays valid. None means it
                never expires on its own.
        """
        expires_at = time.monotonic() + ttl_seconds if ttl_seconds is not None else None
        with self._lock:
            self._entries[key] = (value, expires_at)

    def delete(self, key: str) -> None:
        """Remove one entry, if present.

        Args:
            key: The cache key to remove.
        """
        with self._lock:
            self._entries.pop(key, None)

    def clear(self) -> None:
        """Remove every entry this cache holds."""
        with self._lock:
            self._entries.clear()
