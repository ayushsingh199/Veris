"""Tests for `StorageSettings`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.storage.config import StorageSettings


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
