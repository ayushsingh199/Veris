"""Tests for application settings loading."""

from __future__ import annotations

import pytest

from veris.config import Settings, get_settings


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings fall back to documented defaults when no env vars are set."""
    monkeypatch.delenv("VERIS_ENVIRONMENT", raising=False)
    monkeypatch.delenv("VERIS_LOG_LEVEL", raising=False)
    monkeypatch.delenv("VERIS_LOG_FORMAT", raising=False)

    settings = Settings(_env_file=None)

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.log_format == "console"


def test_settings_reads_env_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings read values from VERIS_-prefixed environment variables."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "production")
    monkeypatch.setenv("VERIS_LOG_LEVEL", "ERROR")

    settings = Settings(_env_file=None)

    assert settings.environment == "production"
    assert settings.log_level == "ERROR"


def test_settings_rejects_invalid_log_level(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unrecognized log level fails validation instead of being silently accepted."""
    monkeypatch.setenv("VERIS_LOG_LEVEL", "NOT_A_LEVEL")

    with pytest.raises(ValueError):
        Settings(_env_file=None)


@pytest.mark.parametrize("profile", ["development", "testing", "staging", "production", "demo"])
def test_settings_accepts_every_runtime_profile(
    monkeypatch: pytest.MonkeyPatch, profile: str
) -> None:
    """Every profile name Phase 12 introduced (Part A) is a valid `environment` value."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", profile)
    assert Settings(_env_file=None).environment == profile


def test_settings_rejects_the_old_test_profile_name(monkeypatch: pytest.MonkeyPatch) -> None:
    """'test' was replaced by 'testing' when the environment literal was widened to 5 profiles."""
    monkeypatch.setenv("VERIS_ENVIRONMENT", "test")
    with pytest.raises(ValueError):
        Settings(_env_file=None)


def test_get_settings_is_cached() -> None:
    """`get_settings` returns the same cached instance across calls."""
    assert get_settings() is get_settings()
