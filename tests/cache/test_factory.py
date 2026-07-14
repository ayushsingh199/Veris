"""Tests for `veris.cache.create_default_cache`."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from veris import config as veris_config
from veris.cache import CacheSettings, MemoryCache, RedisCache, create_default_cache


@pytest.fixture(autouse=True)
def _isolated_settings_cache() -> Iterator[None]:
    """Clear the process-wide `get_settings()` cache around each test.

    `create_default_cache` reads `get_settings().environment`, and
    `get_settings` is intentionally cached for a process's lifetime (Phase
    1) — tests that change `VERIS_ENVIRONMENT` must clear that cache first,
    the same pattern `tests/llm/test_factory.py` already uses for
    `get_llm_settings`.
    """
    veris_config.get_settings.cache_clear()
    yield
    veris_config.get_settings.cache_clear()


def test_explicit_memory_backend_wins_regardless_of_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An explicit backend override wins over the active profile's suggestion."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "production")
    cache = create_default_cache(CacheSettings(backend="memory"))
    assert isinstance(cache, MemoryCache)


def test_explicit_redis_backend_wins_regardless_of_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An explicit backend override wins over the active profile's suggestion."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "development")
    cache = create_default_cache(CacheSettings(backend="redis"))
    assert isinstance(cache, RedisCache)


def test_defaults_to_memory_under_the_development_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No explicit backend + 'development' profile -> MemoryCache."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "development")
    cache = create_default_cache(CacheSettings())
    assert isinstance(cache, MemoryCache)


def test_defaults_to_redis_under_the_production_profile(monkeypatch: pytest.MonkeyPatch) -> None:
    """No explicit backend + 'production' profile -> RedisCache."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "production")
    cache = create_default_cache(CacheSettings())
    assert isinstance(cache, RedisCache)


def test_defaults_to_a_fresh_cache_settings_when_none_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Calling with no settings at all still resolves a usable Cache."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "development")
    assert isinstance(create_default_cache(), MemoryCache)
