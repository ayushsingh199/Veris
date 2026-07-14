"""`RunService`: application-service wrapper over `RunStore` for the `/runs` endpoints.

Composes `RunStore` exactly as it already exists (Phase 7) — no query or
persistence logic is duplicated here, only pagination (in-memory slicing,
since `RunStore.query_runs()` has no native offset/limit) and the
"storage not configured" guard every read/write goes through.
"""

from __future__ import annotations

import logging

from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.evaluation.models import PredictionRecord
from veris.regression.models import RunMetadata
from veris.storage.run_store import RunStore

_LOGGER = logging.getLogger(__name__)


class RunService:
    """Lists, retrieves, and deletes persisted runs."""

    def __init__(self, run_store: RunStore | None) -> None:
        """Initialize the service.

        Args:
            run_store: The persistence backend to read/write runs from.
        """
        self._run_store = run_store

    def list_runs(
        self, *, task_name: str | None, limit: int, offset: int
    ) -> tuple[list[RunMetadata], int]:
        """List runs, optionally filtered by task, with in-memory pagination.

        Args:
            task_name: Only runs for this task name, if given.
            limit: Maximum number of runs to return.
            offset: Number of runs to skip before collecting results.

        Returns:
            A `(page, total)` tuple: this page's `RunMetadata` list, and
            the total count matching the filter across all pages.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
        """
        store = self._require_store()
        matching = store.query_runs(task_name=task_name)
        return matching[offset : offset + limit], len(matching)

    def get_run(self, run_id: str) -> RunMetadata:
        """Retrieve one run's metadata.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `RunMetadata`.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        return self._require_store().get_run_metadata(run_id)

    def get_predictions(self, run_id: str) -> list[PredictionRecord]:
        """Retrieve every per-record prediction persisted with a run.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `PredictionRecord` list, in the order they were persisted.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        return self._require_store().get_run(run_id).predictions

    def delete_run(self, run_id: str) -> None:
        """Delete a run and everything that belongs to it.

        Args:
            run_id: The run identifier to delete.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        self._require_store().delete_run(run_id)
        _LOGGER.info("Deleted run via API: run_id=%s", run_id)

    def _require_store(self) -> RunStore:
        """Return the configured `RunStore`, or raise if none is available.

        Returns:
            The configured `RunStore`.

        Raises:
            ServiceUnavailableAPIError: If no `RunStore` is configured.
        """
        if self._run_store is None:
            raise ServiceUnavailableAPIError(
                "Persistent storage is not configured for this deployment."
            )
        return self._run_store
