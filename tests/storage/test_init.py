"""Tests for `create_default_run_store()`."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.storage.conftest import make_result
from veris.storage import create_default_run_store


def test_create_default_run_store_creates_schema_and_works(tmp_path: Path) -> None:
    """create_default_run_store() with an explicit URL creates a working, schema-ready store."""
    db_path = tmp_path / "veris.db"
    store = create_default_run_store(f"sqlite:///{db_path}")

    assert db_path.exists()
    store.save_run(make_result("run-1"))
    assert store.get_run("run-1").run_id == "run-1"


def test_create_default_run_store_honors_env_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no explicit URL, VERIS_STORAGE_DATABASE_URL is used."""
    db_path = tmp_path / "env-veris.db"
    monkeypatch.setenv("VERIS_STORAGE_DATABASE_URL", f"sqlite:///{db_path}")

    store = create_default_run_store()

    assert db_path.exists()
    store.save_run(make_result("run-1"))
    assert store.get_run("run-1").run_id == "run-1"
