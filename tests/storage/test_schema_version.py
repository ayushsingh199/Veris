"""Tests for Part D: every persisted run carries schema/migration version and timestamps."""

from __future__ import annotations

from datetime import UTC, datetime

from tests.storage.conftest import make_result
from veris.storage.database import Database
from veris.storage.orm.base import MIGRATION_VERSION, SCHEMA_VERSION
from veris.storage.orm.runs import RunRow
from veris.storage.sqlite import SQLiteRunStore


def test_saved_run_carries_current_schema_and_migration_version(
    database: Database, store: SQLiteRunStore
) -> None:
    """A freshly saved run is stamped with the current schema/migration version."""
    before = datetime.now(UTC)
    store.save_run(make_result("run-1"))

    with database.session() as session:
        row = session.get(RunRow, "run-1")
        assert row is not None
        assert row.schema_version == SCHEMA_VERSION
        assert row.migration_version == MIGRATION_VERSION
        assert row.created_at >= before
        assert row.updated_at >= before


def test_updated_at_advances_on_tag_run(database: Database, store: SQLiteRunStore) -> None:
    """Tagging a run bumps its updated_at without changing created_at."""
    store.save_run(make_result("run-1"))
    with database.session() as session:
        row = session.get(RunRow, "run-1")
        assert row is not None
        original_created_at = row.created_at
        original_updated_at = row.updated_at

    store.tag_run("run-1", "baseline")

    with database.session() as session:
        row = session.get(RunRow, "run-1")
        assert row is not None
        assert row.created_at == original_created_at
        assert row.updated_at >= original_updated_at
