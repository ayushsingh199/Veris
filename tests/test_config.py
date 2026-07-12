"""Tests for application settings loading."""

from __future__ import annotations

import pytest

from model_regression_system.config import Settings, get_settings


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings fall back to documented defaults when no env vars are set."""
    monkeypatch.delenv("MRS_ENVIRONMENT", raising=False)
    monkeypatch.delenv("MRS_LOG_LEVEL", raising=False)
    monkeypatch.delenv("MRS_LOG_FORMAT", raising=False)

    settings = Settings(_env_file=None)

    assert settings.environment == "development"
    assert settings.log_level == "INFO"
    assert settings.log_format == "console"


def test_settings_reads_env_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings read values from MRS_-prefixed environment variables."""
    monkeypatch.setenv("MRS_ENVIRONMENT", "production")
    monkeypatch.setenv("MRS_LOG_LEVEL", "ERROR")

    settings = Settings(_env_file=None)

    assert settings.environment == "production"
    assert settings.log_level == "ERROR"


def test_settings_rejects_invalid_log_level(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unrecognized log level fails validation instead of being silently accepted."""
    monkeypatch.setenv("MRS_LOG_LEVEL", "NOT_A_LEVEL")

    with pytest.raises(ValueError):
        Settings(_env_file=None)


def test_get_settings_is_cached() -> None:
    """`get_settings` returns the same cached instance across calls."""
    assert get_settings() is get_settings()
