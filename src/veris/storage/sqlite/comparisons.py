"""`_ComparisonStore`: persists and queries regression comparisons.

Implements the read/write halves of Phase 6's `ComparisonRepository`
contract, plus `query_comparisons` (severity/date-range filtering) that
satisfies Part E's "runs by severity" use case — severity is fundamentally
a property of a *comparison* (baseline vs. candidate), not a single run.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from veris.regression.reports import ComparisonManifest, RegressionResult
from veris.storage.comparison_mappers import (
    comparison_row_to_manifest,
    comparison_row_to_result,
    regression_result_to_row,
)
from veris.storage.database import Database
from veris.storage.exceptions import ComparisonNotFoundInStoreError, StorageError
from veris.storage.orm.comparisons import ComparisonRow

_LOGGER = logging.getLogger(__name__)


class _ComparisonStore:
    """Handles every read/write path against the `comparisons` and `rule_results` tables."""

    def __init__(self, database: Database) -> None:
        """Initialize the comparison store.

        Args:
            database: The database to read from and write to.
        """
        self._database = database

    def save_comparison(self, result: RegressionResult) -> ComparisonManifest:
        """Persist a regression comparison result in a single transaction.

        Args:
            result: The comparison result to persist.

        Returns:
            A manifest describing the persisted comparison.

        Raises:
            StorageError: If persistence fails; no partial data is left behind.
        """
        comparison_id = str(uuid.uuid4())
        with self._database.session() as session:
            try:
                with session.begin():
                    row = regression_result_to_row(result, comparison_id)
                    session.add(row)
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to save comparison: comparison_id=%s", comparison_id)
                raise StorageError(f"Failed to save comparison {comparison_id!r}: {exc}") from exc
        _LOGGER.info("Saved comparison: comparison_id=%s", comparison_id)
        return comparison_row_to_manifest(row)

    def get_comparison(self, comparison_id: str) -> RegressionResult:
        """Retrieve a previously saved comparison result.

        Args:
            comparison_id: The comparison identifier to look up.

        Returns:
            The stored `RegressionResult`.

        Raises:
            ComparisonNotFoundInStoreError: If no comparison with that id has been saved.
        """
        with self._database.session() as session:
            try:
                row = session.get(
                    ComparisonRow,
                    comparison_id,
                    options=[selectinload(ComparisonRow.rule_results)],
                )
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to load comparison: comparison_id=%s", comparison_id)
                raise StorageError(f"Failed to load comparison {comparison_id!r}: {exc}") from exc
            if row is None:
                raise ComparisonNotFoundInStoreError(
                    f"No comparison found with id {comparison_id!r}"
                )
            return comparison_row_to_result(row)

    def list_comparisons(self, task_name: str | None = None) -> list[str]:
        """Return the ids of saved comparisons, optionally filtered by task.

        Args:
            task_name: If given, only return comparisons for this task name.

        Returns:
            Matching comparison ids, ordered oldest to newest.
        """
        return self.query_comparisons(task_name=task_name)

    def query_comparisons(
        self,
        *,
        task_name: str | None = None,
        severity: str | None = None,
        compared_after: datetime | None = None,
        compared_before: datetime | None = None,
    ) -> list[str]:
        """Return the ids of saved comparisons matching every given filter.

        Args:
            task_name: Only comparisons for this task name.
            severity: Only comparisons with this overall severity, e.g. 'CRITICAL'.
            compared_after: Only comparisons performed at or after this time.
            compared_before: Only comparisons performed at or before this time.

        Returns:
            Matching comparison ids, ordered oldest to newest.

        Raises:
            StorageError: If the query fails.
        """
        with self._database.session() as session:
            try:
                stmt = select(ComparisonRow.comparison_id).order_by(ComparisonRow.compared_at)
                if task_name is not None:
                    stmt = stmt.where(ComparisonRow.task_name == task_name)
                if severity is not None:
                    stmt = stmt.where(ComparisonRow.overall_severity == severity)
                if compared_after is not None:
                    stmt = stmt.where(ComparisonRow.compared_at >= compared_after)
                if compared_before is not None:
                    stmt = stmt.where(ComparisonRow.compared_at <= compared_before)
                return list(session.execute(stmt).scalars().all())
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to query comparisons")
                raise StorageError(f"Failed to query comparisons: {exc}") from exc
