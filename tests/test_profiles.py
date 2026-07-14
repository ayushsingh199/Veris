"""Tests for `veris.profiles`."""

from __future__ import annotations

import pytest

from veris.profiles import ProfileDefaults, get_profile_defaults, list_profiles


def test_list_profiles_returns_all_five() -> None:
    """Every documented profile name is listed."""
    assert set(list_profiles()) == {"development", "testing", "staging", "production", "demo"}


@pytest.mark.parametrize("profile", ["development", "testing", "staging", "production", "demo"])
def test_get_profile_defaults_returns_defaults_for_every_profile(profile: str) -> None:
    """Every profile has a registered `ProfileDefaults`."""
    defaults = get_profile_defaults(profile)  # type: ignore[arg-type]
    assert isinstance(defaults, ProfileDefaults)


def test_development_defaults_to_memory_cache_and_debug_logging() -> None:
    """The 'development' profile favors verbose, zero-infra defaults."""
    defaults = get_profile_defaults("development")
    assert defaults.cache_backend == "memory"
    assert defaults.log_level == "DEBUG"
    assert defaults.debug is True


def test_production_defaults_to_redis_cache_and_json_logging() -> None:
    """The 'production' profile favors shared, structured, non-debug defaults."""
    defaults = get_profile_defaults("production")
    assert defaults.cache_backend == "redis"
    assert defaults.log_format == "json"
    assert defaults.debug is False


def test_get_profile_defaults_raises_for_an_unknown_profile() -> None:
    """An unregistered profile name raises KeyError rather than returning a bogus default."""
    with pytest.raises(KeyError):
        get_profile_defaults("bogus")  # type: ignore[arg-type]
