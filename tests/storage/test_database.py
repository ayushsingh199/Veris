"""Tests for `Database`: schema creation, timezone round-tripping, FK enforcement."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from tests.storage.conftest import make_result
from veris.storage.database import Database
from veris.storage.exceptions import StorageError
from veris.storage.orm.runs import MetricRow, RunRow
from veris.storage.sqlite import SQLiteRunStore


def test_create_schema_is_idempotent(database: Database) -> None:
    """Calling create_schema() twice does not raise."""
    database.create_schema()


def test_in_memory_database_shared_across_sessions(database: Database) -> None:
    """A single in-memory Database is visible across multiple sessions (StaticPool)."""
    now = datetime.now(UTC)
    with database.session() as session, session.begin():
        session.add(
            RunRow(
                run_id="run-1",
                task_name="t",
                total_records=1,
                successful_predictions=1,
                failed_predictions=0,
                started_at=now,
                completed_at=now,
                duration_seconds=1.0,
                schema_version=1,
                migration_version=1,
                created_at=now,
                updated_at=now,
            )
        )
    with database.session() as session:
        row = session.get(RunRow, "run-1")
        assert row is not None
        assert row.task_name == "t"


def test_datetime_round_trips_as_timezone_aware_utc(database: Database) -> None:
    """A tz-aware, non-UTC datetime is stored and read back as tz-aware UTC."""
    plus_five = timezone(timedelta(hours=5))
    original = datetime(2026, 1, 1, 12, 0, 0, tzinfo=plus_five)
    with database.session() as session, session.begin():
        session.add(
            RunRow(
                run_id="run-tz",
                task_name="t",
                total_records=1,
                successful_predictions=1,
                failed_predictions=0,
                started_at=original,
                completed_at=original,
                duration_seconds=1.0,
                schema_version=1,
                migration_version=1,
                created_at=original,
                updated_at=original,
            )
        )
    with database.session() as session:
        row = session.get(RunRow, "run-tz")
        assert row is not None
        assert row.started_at.tzinfo is not None
        assert row.started_at == original.astimezone(UTC)


def test_foreign_keys_are_enforced_for_sqlite(database: Database) -> None:
    """Inserting a MetricRow with a non-existent run_id is rejected (PRAGMA foreign_keys=ON)."""
    with database.session() as session:
        session.add(
            MetricRow(run_id="does-not-exist", metric_name="accuracy", value=1.0, details={})
        )
        try:
            session.commit()
            raised = False
        except IntegrityError:
            session.rollback()
            raised = True
    assert raised


def test_cascade_delete_removes_children(database: Database, store: SQLiteRunStore) -> None:
    """Deleting a run removes its metrics/predictions/task/artifact/tags too."""
    result = make_result("run-cascade")
    store.save_run(result, tags=["baseline"])
    store.delete_run("run-cascade")

    with database.session() as session:
        remaining_metrics = session.execute(select(MetricRow)).scalars().all()
        assert remaining_metrics == []


def test_non_sqlite_url_skips_static_pool_and_fk_listener() -> None:
    """A non-SQLite URL creates a plain engine and never registers the SQLite FK listener.

    Uses a fake engine/patched `create_engine` rather than a real
    PostgreSQL/DuckDB URL, since resolving a real non-SQLite dialect would
    require that driver to be installed.
    """
    with (
        patch("veris.storage.database.create_engine") as mock_create_engine,
        patch("veris.storage.database.event.listen") as mock_listen,
    ):
        Database("postgresql://user:pass@localhost/veris")

    mock_create_engine.assert_called_once_with("postgresql://user:pass@localhost/veris")
    mock_listen.assert_not_called()


def test_create_schema_wraps_unexpected_errors(database: Database) -> None:
    """create_schema wraps a metadata.create_all failure in StorageError."""
    with (
        patch(
            "veris.storage.database.Base.metadata.create_all",
            side_effect=SQLAlchemyError("boom"),
        ),
        pytest.raises(StorageError),
    ):
        database.create_schema()


def test_dispose_releases_the_engines_connection_pool(database: Database) -> None:
    """dispose() (Phase 12 Part B: graceful shutdown) disposes the underlying engine."""
    with patch.object(database._engine, "dispose") as mock_dispose:
        database.dispose()
    mock_dispose.assert_called_once()


def test_sqlite_run_store_exposes_its_database(database: Database, store: SQLiteRunStore) -> None:
    """`SQLiteRunStore.database` returns the exact Database it was constructed with."""
    assert store.database is database
