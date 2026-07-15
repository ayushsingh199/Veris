"""Persistent storage: `RunStore`, its SQLite backend, and legacy repository adapters.

Operates entirely on `EvaluationResult`/`RunMetadata`/`RegressionResult`
models already defined by `veris.evaluation` (Phase 5) and
`veris.regression` (Phase 6) — nothing here changes those packages'
zero-config filesystem defaults; this is an additional, opt-in backend.
"""

from __future__ import annotations

import logging

from veris.storage.config import StorageSettings, detect_cloud_provider, resolve_database_url
from veris.storage.database import Database
from veris.storage.exceptions import (
    ComparisonNotFoundInStoreError,
    DuplicateRunError,
    RunNotFoundInStoreError,
    StorageError,
)
from veris.storage.exporters import export_run_to_csv, export_run_to_json
from veris.storage.legacy_adapters import (
    SQLiteEvaluationRepository,
    SQLiteRunHistoryRepository,
    SQLiteRunRepository,
)
from veris.storage.run_store import RunStore
from veris.storage.sqlite import SQLiteRunStore

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "ComparisonNotFoundInStoreError",
    "Database",
    "DuplicateRunError",
    "RunNotFoundInStoreError",
    "RunStore",
    "SQLiteEvaluationRepository",
    "SQLiteRunHistoryRepository",
    "SQLiteRunRepository",
    "SQLiteRunStore",
    "StorageError",
    "StorageSettings",
    "create_default_run_store",
    "detect_cloud_provider",
    "export_run_to_csv",
    "export_run_to_json",
    "resolve_database_url",
]


def create_default_run_store(database_url: str | None = None) -> SQLiteRunStore:
    """Compose a ready-to-use `SQLiteRunStore` with sensible, zero-config defaults.

    Creates the database schema if it doesn't already exist.

    Args:
        database_url: A SQLAlchemy database URL. Defaults to
            `StorageSettings().database_url` — an explicit
            `VERIS_STORAGE_DATABASE_URL` if set, otherwise
            `resolve_database_url()`'s cloud-aware default (see
            `veris.storage.config`).

    Returns:
        A `SQLiteRunStore` backed by a schema-ready database.

    Raises:
        StorageError: If schema creation fails.
    """
    resolved_url = database_url or StorageSettings().database_url
    database = Database(resolved_url)
    database.create_schema()
    _LOGGER.info("Created default run store: url=%s", resolved_url)
    return SQLiteRunStore(database)
