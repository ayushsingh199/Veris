"""Database connection management: engine, sessions, schema creation.

Isolated from every store/repository so swapping SQLite for another
SQLAlchemy-supported backend (PostgreSQL, DuckDB, ...) means changing a
connection URL, not any query or persistence code.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from veris.storage.exceptions import StorageError
from veris.storage.orm.base import Base

_LOGGER = logging.getLogger(__name__)


class Database:
    """Owns a SQLAlchemy engine and hands out short-lived, serialized `Session`s.

    Every store method opens its own `Session` via `session()` rather than
    holding one open across calls — the safe pattern for sharing a
    `Database` instance across threads (SQLAlchemy `Session`s are not
    thread-safe; `Engine`s are). `session()` additionally serializes access
    with an internal lock: SQLite allows only one writer at a time regardless
    of connection count, and in-memory SQLite goes further by sharing a
    single physical connection (`StaticPool`) across every thread, which is
    only safe if callers never issue overlapping transactions on it. A
    coarse-grained lock is the simplest correct fix for both cases.
    """

    def __init__(self, database_url: str = "sqlite:///./veris.db") -> None:
        """Initialize the database connection.

        Args:
            database_url: A SQLAlchemy database URL. In-memory SQLite URLs
                (containing ':memory:') are automatically configured with a
                `StaticPool` so a single connection is shared across
                threads, which is required for in-memory databases to be
                visible outside the connection that created them.
        """
        self._database_url = database_url
        is_memory_sqlite = database_url.startswith("sqlite") and ":memory:" in database_url
        if is_memory_sqlite:
            self._engine: Engine = create_engine(
                database_url,
                poolclass=StaticPool,
                connect_args={"check_same_thread": False},
            )
        else:
            self._engine = create_engine(database_url)

        if database_url.startswith("sqlite"):
            event.listen(self._engine, "connect", _enable_sqlite_foreign_keys)

        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)
        self._lock = threading.Lock()
        _LOGGER.info("Initialized database: url=%s", database_url)

    def create_schema(self) -> None:
        """Create every table that doesn't already exist.

        Raises:
            StorageError: If schema creation fails.
        """
        try:
            Base.metadata.create_all(self._engine)
        except SQLAlchemyError as exc:
            _LOGGER.exception("Failed to create database schema: url=%s", self._database_url)
            raise StorageError(f"Failed to create database schema: {exc}") from exc
        _LOGGER.info("Database schema ready: url=%s", self._database_url)

    def dispose(self) -> None:
        """Release every pooled connection this database's engine holds.

        Intended for graceful shutdown: once called, this `Database`
        should not be used again.
        """
        self._engine.dispose()
        _LOGGER.info("Disposed database engine: url=%s", self._database_url)

    @contextmanager
    def session(self) -> Iterator[Session]:
        """Open a new session, holding this database's lock for its lifetime.

        Use as a context manager: `with db.session() as s:`. The lock is
        released as soon as the `with` block exits, so callers should keep
        each call short — exactly the "one transaction per call" pattern
        every store method already follows.

        Yields:
            A new `Session` bound to this database's engine.
        """
        with self._lock, self._session_factory() as session:
            yield session


def _enable_sqlite_foreign_keys(dbapi_connection: object, _connection_record: object) -> None:
    """Turn on SQLite foreign key enforcement for a new connection.

    SQLite disables `ON DELETE CASCADE` (and all FK enforcement) by
    default; without this, deleting a run would silently orphan its
    predictions, metrics, task, artifact, and tag rows instead of
    cascading.

    Args:
        dbapi_connection: The raw DB-API connection SQLAlchemy just opened.
        _connection_record: Unused pool bookkeeping object (required by the
            `event.listen` "connect" signature).
    """
    cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
