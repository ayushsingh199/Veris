"""Typed exceptions for the persistent storage layer."""

from __future__ import annotations


class StorageError(Exception):
    """Base class for all `RunStore` / SQLite backend errors."""


class RunNotFoundInStoreError(StorageError):
    """Raised when a requested run has not been persisted."""


class DuplicateRunError(StorageError):
    """Raised when `save_run` is called with a `run_id` that already exists.

    Runs are immutable once persisted, matching the rest of Veris (prompt
    and dataset versions are never edited in place either) — a duplicate
    save is treated as a caller bug, not silently overwritten.
    """


class ComparisonNotFoundInStoreError(StorageError):
    """Raised when a requested comparison has not been persisted."""
