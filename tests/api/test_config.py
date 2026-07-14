"""Tests for `APISettings`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.api.config import APISettings, get_api_settings


def test_defaults_use_no_authentication() -> None:
    """A zero-config APISettings defaults to auth_mode='none'."""
    settings = APISettings(_env_file=None)
    assert settings.auth_mode == "none"
    assert settings.api_keys == []


def test_api_key_mode_requires_at_least_one_key() -> None:
    """Constructing with auth_mode='api_key' but no keys raises."""
    with pytest.raises(ValidationError, match="api_keys must be configured"):
        APISettings(auth_mode="api_key", api_keys=[], _env_file=None)


def test_api_key_mode_accepts_configured_keys() -> None:
    """Constructing with auth_mode='api_key' and at least one key succeeds."""
    settings = APISettings(auth_mode="api_key", api_keys=["k1"], _env_file=None)
    assert settings.api_keys == ["k1"]


def test_get_api_settings_returns_an_instance() -> None:
    """get_api_settings() builds a real APISettings from the environment."""
    assert isinstance(get_api_settings(), APISettings)


def test_get_api_settings_logs_and_reraises_on_invalid_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """get_api_settings() propagates (and logs) a validation failure rather than swallowing it."""
    monkeypatch.setenv("VERIS_API_AUTH_MODE", "api_key")
    monkeypatch.delenv("VERIS_API_API_KEYS", raising=False)
    with pytest.raises(ValidationError, match="api_keys must be configured"):
        get_api_settings()
