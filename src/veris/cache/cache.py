"""`Cache`: the port every backend (in-memory, Redis, ...) implements.

Deliberately synchronous: every current caller (`ConfigService`,
`get_release_info()`) is itself synchronous, and a cache lookup is fast
enough that blocking briefly inside an `async def` route is an acceptable
tradeoff for this system's scale — a future high-throughput deployment
could add an async variant without changing this port's shape.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Cache(ABC):
    """A key/value cache with optional per-entry expiry."""

    @abstractmethod
    def get(self, key: str) -> Any | None:
        """Look up a cached value.

        Args:
            key: The cache key.

        Returns:
            The cached value, or None if missing, expired, or on a
            backend failure (a cache is never allowed to raise into its
            caller's business logic).
        """
        raise NotImplementedError

    @abstractmethod
    def set(self, key: str, value: Any, *, ttl_seconds: float | None = None) -> None:
        """Store a value, replacing any existing entry for `key`.

        Args:
            key: The cache key.
            value: The value to store. Must be JSON-serializable for
                backends (like Redis) that serialize over the wire.
            ttl_seconds: How long the entry stays valid. None means it
                never expires on its own.
        """
        raise NotImplementedError

    @abstractmethod
    def delete(self, key: str) -> None:
        """Remove one entry, if present.

        Args:
            key: The cache key to remove.
        """
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        """Remove every entry this cache holds."""
        raise NotImplementedError
