"""`_RunReader`: single-run lookups (Part A's "load runs" / "load summaries" /
"load artifacts" / metadata responsibilities).

Every method opens its own session and finishes converting the ORM row to
a Pydantic model before that session closes — lazy-loaded relationship
attributes (`task`, `metrics`, `predictions`, `artifact`, `tags`) are only
safe to touch while the session is open.
"""

from __future__ import annotations

import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from veris.evaluation.results import ArtifactManifest, EvaluationResult, EvaluationSummary
from veris.regression.models import RunMetadata
from veris.storage.database import Database
from veris.storage.exceptions import RunNotFoundInStoreError, StorageError
from veris.storage.mappers import (
    run_row_to_manifest,
    run_row_to_metadata,
    run_row_to_result,
    run_row_to_summary,
)
from veris.storage.orm.runs import RunRow

_LOGGER = logging.getLogger(__name__)


class _RunReader:
    """Handles every single-run read path against the `runs` table and its children."""

    def __init__(self, database: Database) -> None:
        """Initialize the reader.

        Args:
            database: The database to read from.
        """
        self._database = database

    def get_run(self, run_id: str) -> EvaluationResult:
        """Load a run's full `EvaluationResult`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The reconstructed `EvaluationResult`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
            StorageError: If the run has no persisted task configuration, or the read fails.
        """
        with self._database.session() as session:
            run_row = self._get_or_raise(session, run_id)
            try:
                return run_row_to_result(run_row)
            except ValueError as exc:
                raise StorageError(str(exc)) from exc

    def get_summary(self, run_id: str) -> EvaluationSummary:
        """Load a run's `EvaluationSummary`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `EvaluationSummary`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        with self._database.session() as session:
            run_row = self._get_or_raise(session, run_id)
            return run_row_to_summary(run_row)

    def get_artifact_manifest(self, run_id: str) -> ArtifactManifest:
        """Load a run's artifact manifest.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `ArtifactManifest`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        with self._database.session() as session:
            run_row = self._get_or_raise(session, run_id)
            return run_row_to_manifest(run_row, run_row.artifact)

    def get_run_metadata(self, run_id: str) -> RunMetadata:
        """Load a run's lightweight, queryable `RunMetadata`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `RunMetadata`, including its current tags.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
        with self._database.session() as session:
            run_row = self._get_or_raise(session, run_id)
            tags = sorted(tag_row.tag for tag_row in run_row.tags)
            return run_row_to_metadata(run_row, tags)

    def _get_or_raise(self, session: Session, run_id: str) -> RunRow:
        """Load a `RunRow` by id, or raise if it doesn't exist.

        Args:
            session: The open session to query with.
            run_id: The run identifier to look up.

        Returns:
            The matching `RunRow`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
            StorageError: If the read fails.
        """
        try:
            run_row = session.get(RunRow, run_id)
        except SQLAlchemyError as exc:
            _LOGGER.exception("Failed to load run: run_id=%s", run_id)
            raise StorageError(f"Failed to load run {run_id!r}: {exc}") from exc
        if run_row is None:
            raise RunNotFoundInStoreError(f"No run found with id {run_id!r}")
        return run_row
