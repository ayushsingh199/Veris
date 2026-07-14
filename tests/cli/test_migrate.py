"""Tests for `veris migrate`."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

from veris.cli import migrate


def test_run_creates_the_schema_at_the_given_url(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """run() creates every table and prints a confirmation with version info."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    exit_code = migrate.run(argparse.Namespace(database_url=database_url))

    assert exit_code == 0
    engine = create_engine(database_url)
    tables = inspect(engine).get_table_names()
    assert "runs" in tables

    output = capsys.readouterr().out
    assert "Schema ready" in output
    assert "schema_version" in output


def test_run_defaults_to_storage_settings_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without --database-url, StorageSettings' own default is used."""
    monkeypatch.chdir(tmp_path)
    exit_code = migrate.run(argparse.Namespace(database_url=None))
    assert exit_code == 0
    assert (tmp_path / "veris.db").exists()


def test_register_database_url_defaults_to_none() -> None:
    """--database-url is optional, defaulting to None."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    migrate.register(subparsers)

    args = parser.parse_args(["migrate"])
    assert args.database_url is None
