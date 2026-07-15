"""Database connection management: engine, sessions, schema creation.

Isolated from every store/repository so swapping SQLite for another
SQLAlchemy-supported backend (PostgreSQL, DuckDB, ...) means changing a
connection URL, not any query or persistence code.
"""

from __future__ import annotations

import logging
import os
import tempfile
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from veris.storage.config import detect_cloud_provider, resolve_database_url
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

    def __init__(self, database_url: str | None = None) -> None:
        """Initialize the database connection.

        Args:
            database_url: A SQLAlchemy database URL. Defaults to
                `resolve_database_url()` (see `veris.storage.config`) when
                omitted — the platform `DATABASE_URL` if set, a
                temp-directory SQLite file on a detected Render/Railway
                deployment, or a local `./veris.db` file otherwise. A bare
                `postgres://` scheme (as Render/Heroku-style platforms
                inject it) is normalized to `postgresql://`, which
                SQLAlchemy requires. For a file-based (non-`:memory:`)
                SQLite URL, the parent directory is created if missing and
                its write permission is verified; the URL is transparently
                redirected to the system temp directory if that location
                turns out not to be writable (e.g. a platform-mounted disk
                attached with unexpected ownership, or a non-writable
                current working directory) — logged loudly either way,
                never silent. In-memory SQLite URLs (containing
                ':memory:') are automatically configured with a
                `StaticPool` so a single connection is shared across
                threads, which is required for in-memory databases to be
                visible outside the connection that created them.
        """
        raw_url = database_url if database_url is not None else resolve_database_url()
        resolved_url = _normalize_database_url(raw_url)
        is_memory_sqlite = resolved_url.startswith("sqlite") and ":memory:" in resolved_url
        if resolved_url.startswith("sqlite") and not is_memory_sqlite:
            resolved_url = _ensure_sqlite_directory_writable(resolved_url)

        self._database_url = resolved_url
        if is_memory_sqlite:
            self._engine: Engine = create_engine(
                resolved_url,
                poolclass=StaticPool,
                connect_args={"check_same_thread": False},
            )
        else:
            self._engine = create_engine(resolved_url)

        if resolved_url.startswith("sqlite"):
            event.listen(self._engine, "connect", _enable_sqlite_foreign_keys)

        self._session_factory = sessionmaker(bind=self._engine, expire_on_commit=False)
        self._lock = threading.Lock()
        _LOGGER.info(
            "Initialized database: url=%s backend=%s detected_environment=%s",
            resolved_url,
            (
                "sqlite"
                if resolved_url.startswith("sqlite")
                else "postgresql" if resolved_url.startswith("postgresql") else "other"
            ),
            detect_cloud_provider() or "local",
        )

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


_POSTGRES_LEGACY_SCHEME = "postgres://"
_POSTGRES_SCHEME = "postgresql://"


def _normalize_database_url(database_url: str) -> str:
    """Rewrite a legacy `postgres://` URL to the `postgresql://` scheme SQLAlchemy requires.

    Render, Heroku, and similar platforms inject a managed Postgres
    add-on's connection string as `DATABASE_URL` using the legacy
    `postgres://` scheme; SQLAlchemy 1.4+ raises `NoSuchModuleError` on
    that scheme outright. Every other URL (including every `sqlite://`
    variant) passes through unchanged.

    Args:
        database_url: The raw SQLAlchemy database URL.

    Returns:
        `database_url`, with a leading `postgres://` rewritten to
        `postgresql://` if present.
    """
    if database_url.startswith(_POSTGRES_LEGACY_SCHEME):
        return _POSTGRES_SCHEME + database_url[len(_POSTGRES_LEGACY_SCHEME) :]
    return database_url


def _ensure_sqlite_directory_writable(database_url: str) -> str:
    """Ensure a file-based SQLite URL's parent directory exists and is writable.

    Creates the directory if it's simply missing (a fresh deployment
    target — a newly attached disk, an unset data directory — may not have
    it yet; SQLite raises an opaque `unable to open database file` instead
    of creating it). If the directory exists but genuinely can't be
    written to (e.g. a platform-managed disk mounted with unexpected
    ownership, or a non-writable current working directory when the URL is
    a relative path like the local default `./veris.db`), the URL is
    redirected to the system temp directory instead of failing outright —
    logged loudly, never silently. Any other filesystem failure (disk
    full, invalid path, ...) is not this function's problem to hide: it
    propagates immediately.

    A relative path's parent is always resolved to an absolute directory
    before being checked — `./veris.db`'s parent is the current working
    directory, which is not guaranteed to be writable just because it
    exists (e.g. `/app` in this project's own Docker image, owned by
    root); every path is verified the same way regardless of whether it
    started out relative or absolute.

    Args:
        database_url: A `sqlite://`-scheme URL that is not `:memory:`.

    Returns:
        `database_url` unchanged, unless its directory isn't writable — in
        which case a URL pointing at the same filename inside the system
        temp directory is returned instead.
    """
    db_path_str = make_url(database_url).database
    if not db_path_str:
        return database_url

    db_path = Path(db_path_str)
    parent = db_path.parent
    resolved_parent = parent.resolve()
    directory_already_existed = resolved_parent.is_dir()

    try:
        parent.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        return _redirect_to_temp_dir(db_path, resolved_parent, exc)

    if not os.access(resolved_parent, os.W_OK):
        return _redirect_to_temp_dir(
            db_path,
            resolved_parent,
            PermissionError(f"{resolved_parent} exists but is not writable"),
        )

    _LOGGER.info(
        "SQLite directory ready: path=%s directory_created=%s write_permission_verified=True",
        resolved_parent,
        not directory_already_existed,
    )
    return database_url


def _redirect_to_temp_dir(db_path: Path, parent: Path, exc: Exception) -> str:
    """Build a `sqlite:///` URL pointing at `db_path`'s filename inside the system temp dir.

    Args:
        db_path: The originally configured SQLite file path.
        parent: `db_path`'s parent directory, which turned out to be unusable.
        exc: The error that made `parent` unusable, logged for operators.

    Returns:
        A `sqlite:///<temp dir>/<filename>` URL.
    """
    fallback = Path(tempfile.gettempdir()) / db_path.name
    _LOGGER.warning(
        "SQLite directory %s is not usable (%s); falling back to %s. Set "
        "VERIS_STORAGE_DATABASE_URL to a writable, persistent path to avoid "
        "this permanently — data in a temp directory does not survive a restart.",
        parent,
        exc,
        fallback,
    )
    return f"sqlite:///{fallback}"
