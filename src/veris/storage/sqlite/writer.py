"""`_RunWriter`: every operation that mutates run data, each in its own transaction.

Every method opens a fresh session and wraps its work in `session.begin()`,
which commits on normal exit and rolls back (re-raising) on any exception —
this is what makes `save_run` a single all-or-nothing transaction (Part C).
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from veris.evaluation.results import EvaluationResult, EvaluationSummary
from veris.regression.models import RunMetadata
from veris.storage.database import Database
from veris.storage.exceptions import DuplicateRunError, RunNotFoundInStoreError, StorageError
from veris.storage.mappers import run_row_to_metadata
from veris.storage.orm.base import MIGRATION_VERSION, SCHEMA_VERSION
from veris.storage.orm.runs import RunRow, RunTagRow
from veris.storage.row_builders import build_metric_rows, build_run_row, build_summary_only_row

_LOGGER = logging.getLogger(__name__)


class _RunWriter:
    """Handles every write path against the `runs` table and its children."""

    def __init__(self, database: Database) -> None:
        """Initialize the writer.

        Args:
            database: The database to write to.
        """
        self._database = database

    def save_run(self, result: EvaluationResult, tags: Sequence[str] = ()) -> RunMetadata:
        """Persist a complete evaluation run in a single transaction.

        Args:
            result: The full evaluation result to persist.
            tags: Tags to assign to the run as part of the same transaction.

        Returns:
            The newly persisted run's `RunMetadata`.

        Raises:
            DuplicateRunError: If a run with this `run_id` already exists.
            StorageError: If persistence fails; no partial data is left behind.
        """
        now = datetime.now(UTC)
        unique_tags = sorted(set(tags))
        with self._database.session() as session:
            try:
                with session.begin():
                    if session.get(RunRow, result.run_id) is not None:
                        raise DuplicateRunError(f"Run {result.run_id!r} already exists")
                    run_row = build_run_row(
                        result,
                        schema_version=SCHEMA_VERSION,
                        migration_version=MIGRATION_VERSION,
                        now=now,
                    )
                    session.add(run_row)
                    for tag in unique_tags:
                        session.add(RunTagRow(run_id=result.run_id, tag=tag, created_at=now))
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to save run: run_id=%s", result.run_id)
                raise StorageError(f"Failed to save run {result.run_id!r}: {exc}") from exc
        _LOGGER.info("Saved run: run_id=%s tags=%s", result.run_id, unique_tags)
        return run_row_to_metadata(run_row, tags=unique_tags)

    def save_summary_only(self, summary: EvaluationSummary) -> None:
        """Persist (or refresh) a run's summary and metrics, without task or predictions.

        If the run already exists, its run-level fields and metrics are
        replaced in place; task configuration and predictions (if any were
        previously saved via `save_run`) are left untouched.

        Args:
            summary: The evaluation summary to persist.

        Raises:
            StorageError: If persistence fails.
        """
        now = datetime.now(UTC)
        with self._database.session() as session:
            try:
                with session.begin():
                    existing = session.get(RunRow, summary.run_id)
                    if existing is None:
                        session.add(
                            build_summary_only_row(
                                summary,
                                schema_version=SCHEMA_VERSION,
                                migration_version=MIGRATION_VERSION,
                                now=now,
                            )
                        )
                    else:
                        existing.task_name = summary.task_name
                        existing.total_records = summary.total_records
                        existing.successful_predictions = summary.successful_predictions
                        existing.failed_predictions = summary.failed_predictions
                        existing.started_at = summary.started_at
                        existing.completed_at = summary.completed_at
                        existing.duration_seconds = summary.duration_seconds
                        existing.updated_at = now
                        existing.metrics = build_metric_rows(summary.metrics)
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to save run summary: run_id=%s", summary.run_id)
                raise StorageError(f"Failed to save summary {summary.run_id!r}: {exc}") from exc
        _LOGGER.info("Saved run summary: run_id=%s", summary.run_id)

    def tag_run(self, run_id: str, tag: str) -> None:
        """Assign a tag to a run. Idempotent: re-applying the same tag is a no-op.

        Args:
            run_id: The run identifier to tag.
            tag: The tag to assign.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
            StorageError: If persistence fails.
        """
        now = datetime.now(UTC)
        with self._database.session() as session:
            try:
                with session.begin():
                    run_row = session.get(RunRow, run_id)
                    if run_row is None:
                        raise RunNotFoundInStoreError(f"No run found with id {run_id!r}")
                    already_tagged = session.execute(
                        select(RunTagRow).where(RunTagRow.run_id == run_id, RunTagRow.tag == tag)
                    ).scalar_one_or_none()
                    if already_tagged is None:
                        session.add(RunTagRow(run_id=run_id, tag=tag, created_at=now))
                        run_row.updated_at = now
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to tag run: run_id=%s tag=%s", run_id, tag)
                raise StorageError(f"Failed to tag run {run_id!r}: {exc}") from exc
        _LOGGER.info("Tagged run: run_id=%s tag=%s", run_id, tag)

    def delete_run(self, run_id: str) -> None:
        """Delete a run and every row that belongs to it.

        Args:
            run_id: The run identifier to delete.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
            StorageError: If deletion fails.
        """
        with self._database.session() as session:
            try:
                with session.begin():
                    run_row = session.get(RunRow, run_id)
                    if run_row is None:
                        raise RunNotFoundInStoreError(f"No run found with id {run_id!r}")
                    session.delete(run_row)
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to delete run: run_id=%s", run_id)
                raise StorageError(f"Failed to delete run {run_id!r}: {exc}") from exc
        _LOGGER.info("Deleted run: run_id=%s", run_id)
