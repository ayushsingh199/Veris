"""Tests for `StorageSettings` and the cloud-aware `resolve_database_url()`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.storage.config import StorageSettings, detect_cloud_provider, resolve_database_url

_CLOUD_ENV_VARS = ("RENDER", "RENDER_SERVICE_ID", "RAILWAY_ENVIRONMENT", "RAILWAY_PROJECT_ID")


@pytest.fixture(autouse=True)
def _clear_cloud_and_database_url_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test in this module starts from a clean, deterministic environment.

    Without this, these tests' outcomes would silently depend on whatever
    happens to be set in the ambient shell/CI environment, rather than on
    what each test explicitly sets up.
    """
    for var in (*_CLOUD_ENV_VARS, "DATABASE_URL"):
        monkeypatch.delenv(var, raising=False)


def test_default_database_url_is_local_sqlite_file() -> None:
    """With no environment override, database_url defaults to a local SQLite file."""
    settings = StorageSettings(_env_file=None)
    assert settings.database_url == "sqlite:///./veris.db"


def test_database_url_can_be_overridden() -> None:
    """database_url can be set directly (mirroring VERIS_STORAGE_DATABASE_URL)."""
    settings = StorageSettings(database_url="sqlite:///:memory:")
    assert settings.database_url == "sqlite:///:memory:"


def test_blank_database_url_is_rejected() -> None:
    """A blank database_url fails validation."""
    with pytest.raises(ValidationError):
        StorageSettings(database_url="   ")


def test_explicit_database_url_wins_even_on_a_detected_cloud_platform(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """VERIS_STORAGE_DATABASE_URL always wins, regardless of platform detection."""
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.setenv("VERIS_STORAGE_DATABASE_URL", "sqlite:///./explicit.db")
    settings = StorageSettings(_env_file=None)
    assert settings.database_url == "sqlite:///./explicit.db"


class TestDetectCloudProvider:
    """Tests for `detect_cloud_provider()`."""

    def test_returns_none_locally(self) -> None:
        assert detect_cloud_provider() is None

    def test_detects_render_via_render_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RENDER", "true")
        assert detect_cloud_provider() == "render"

    def test_detects_render_via_service_id(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RENDER_SERVICE_ID", "srv-abc123")
        assert detect_cloud_provider() == "render"

    def test_detects_railway_via_environment_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")
        assert detect_cloud_provider() == "railway"

    def test_detects_railway_via_project_id(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAILWAY_PROJECT_ID", "proj-abc123")
        assert detect_cloud_provider() == "railway"

    def test_render_takes_priority_when_both_are_somehow_set(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("RENDER", "true")
        monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")
        assert detect_cloud_provider() == "render"


class TestResolveDatabaseUrl:
    """Tests for `resolve_database_url()`'s priority order."""

    def test_local_default_with_nothing_set(self) -> None:
        assert resolve_database_url() == "sqlite:///./veris.db"

    def test_uses_database_url_env_var_when_set(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host/db")
        assert resolve_database_url() == "postgresql://user:pass@host/db"

    def test_falls_back_to_temp_dir_on_render(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RENDER", "true")
        assert resolve_database_url() == "sqlite:////tmp/veris.db"

    def test_falls_back_to_temp_dir_on_railway(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("RAILWAY_ENVIRONMENT", "production")
        assert resolve_database_url() == "sqlite:////tmp/veris.db"

    def test_database_url_takes_priority_over_render_detection(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A generic DATABASE_URL (e.g. a managed Postgres add-on) beats the SQLite fallback."""
        monkeypatch.setenv("RENDER", "true")
        monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@host/db")
        assert resolve_database_url() == "postgresql://user:pass@host/db"
