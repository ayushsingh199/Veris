"""`RegressionService`: application-service wrapper over `ComparisonRepository`.

Deliberately depends on the portable `ComparisonRepository` port (Phase 6),
not `SQLiteRunStore` directly — severity filtering and pagination happen
in-memory here rather than reaching for `SQLiteRunStore`-specific query
methods, so this service works unmodified against any future
`ComparisonRepository` backend.
"""

from __future__ import annotations

import logging

from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.regression.reports import RegressionResult
from veris.regression.repository import ComparisonRepository

_LOGGER = logging.getLogger(__name__)


class RegressionService:
    """Lists and retrieves persisted regression comparisons."""

    def __init__(self, comparison_repository: ComparisonRepository | None) -> None:
        """Initialize the service.

        Args:
            comparison_repository: The persistence backend to read comparisons from.
        """
        self._comparison_repository = comparison_repository

    def list_regressions(
        self, *, task_name: str | None, severity: str | None, limit: int, offset: int
    ) -> tuple[list[tuple[str, RegressionResult]], int]:
        """List comparisons, optionally filtered by task and severity.

        Args:
            task_name: Only comparisons for this task name, if given.
            severity: Only comparisons with this overall severity, if given.
            limit: Maximum number of comparisons to return.
            offset: Number of comparisons to skip before collecting results.

        Returns:
            A `(page, total)` tuple: this page's `(comparison_id, RegressionResult)`
            pairs, and the total count matching the filter across all pages.

        Raises:
            ServiceUnavailableAPIError: If no `ComparisonRepository` is configured.
        """
        repository = self._require_repository()
        comparison_ids = repository.list_comparisons(task_name=task_name)
        matching = [(cid, repository.get_comparison(cid)) for cid in comparison_ids]
        if severity is not None:
            matching = [
                (cid, result)
                for cid, result in matching
                if result.summary.overall_severity == severity
            ]
        return matching[offset : offset + limit], len(matching)

    def get_regression(self, comparison_id: str) -> RegressionResult:
        """Retrieve one comparison.

        Args:
            comparison_id: The comparison identifier to look up.

        Returns:
            The persisted `RegressionResult`.

        Raises:
            ServiceUnavailableAPIError: If no `ComparisonRepository` is configured.
            ComparisonNotFoundInStoreError: If no comparison with that id has been saved.
        """
        return self._require_repository().get_comparison(comparison_id)

    def _require_repository(self) -> ComparisonRepository:
        """Return the configured `ComparisonRepository`, or raise if none is available.

        Returns:
            The configured `ComparisonRepository`.

        Raises:
            ServiceUnavailableAPIError: If no `ComparisonRepository` is configured.
        """
        if self._comparison_repository is None:
            raise ServiceUnavailableAPIError(
                "Persistent storage is not configured for this deployment."
            )
        return self._comparison_repository
