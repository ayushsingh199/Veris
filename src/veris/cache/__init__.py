"""A `Cache` abstraction with in-memory and Redis-backed implementations.

`create_default_cache()` picks a backend the same way every other
`create_default_*` factory in this codebase resolves its default: an
explicit override (`CacheSettings.backend`) wins; otherwise the active
runtime profile's suggestion (`veris.profiles.get_profile_defaults`)
applies. Nothing that uses a `Cache` needs to know which backend is
active.
"""

from __future__ import annotations

import logging

from veris.cache.cache import Cache
from veris.cache.config import CacheSettings
from veris.cache.memory import MemoryCache
from veris.cache.redis_cache import RedisCache
from veris.config import get_settings
from veris.profiles import get_profile_defaults

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "Cache",
    "CacheSettings",
    "MemoryCache",
    "RedisCache",
    "create_default_cache",
]


def create_default_cache(settings: CacheSettings | None = None) -> Cache:
    """Compose a ready-to-use `Cache` with a sensible, profile-aware default.

    Args:
        settings: The cache configuration to build from. Defaults to
            `CacheSettings()` (reads `VERIS_CACHE_*` env vars).

    Returns:
        A `MemoryCache` or `RedisCache`, chosen by `settings.backend` if
        set, otherwise by the active runtime profile's suggestion.
    """
    resolved_settings = settings or CacheSettings()
    backend = (
        resolved_settings.backend or get_profile_defaults(get_settings().environment).cache_backend
    )
    if backend == "redis":
        _LOGGER.info("Created default cache: backend=redis url=%s", resolved_settings.redis_url)
        return RedisCache(resolved_settings.redis_url)
    _LOGGER.info("Created default cache: backend=memory")
    return MemoryCache()
