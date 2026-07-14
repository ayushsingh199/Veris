"""DI provider for the app's `Cache` instance."""

from __future__ import annotations

from fastapi import Request

from veris.cache.cache import Cache


def get_cache(request: Request) -> Cache:
    """Return the app's configured `Cache`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `Cache` built once at app startup.
    """
    cache: Cache = request.app.state.cache
    return cache
