"""`DatasetService`: application-service wrapper over `GoldenDatasetLoader`.

Composes the unchanged Phase 4 `GoldenDatasetLoader` — search, tag/
difficulty filtering, pagination, and statistics are assembled here from
its existing `load_all()`/`filter_by_tag()`/`filter_by_difficulty()`/
`statistics()` methods, never by reimplementing dataset access.
"""

from __future__ import annotations

import logging

from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.golden_dataset.models import Difficulty, EmailRecord
from veris.golden_dataset.statistics import DatasetStatistics

_LOGGER = logging.getLogger(__name__)


class DatasetService:
    """Lists, searches, and summarizes golden dataset records for the API layer."""

    def __init__(self, dataset_loader: GoldenDatasetLoader) -> None:
        """Initialize the service.

        Args:
            dataset_loader: Loads and filters golden dataset records.
        """
        self._dataset_loader = dataset_loader

    def list_records(
        self,
        *,
        tag: str | None = None,
        difficulty: Difficulty | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EmailRecord], int]:
        """List golden dataset records, optionally filtered, as one page.

        Args:
            tag: Only records carrying this tag, if given.
            difficulty: Only records at this difficulty, if given.
            search: A case-insensitive substring to match against the
                email text, expected summary, or record id, if given.
            limit: Maximum number of records to return.
            offset: Number of matching records to skip before collecting results.

        Returns:
            A `(page, total)` tuple: this page's records, and the total
            count of records matching every filter (before pagination).

        Raises:
            DatasetNotFoundError: If no dataset files are available.
        """
        records = self._dataset_loader.load_all()
        if tag is not None:
            records = [record for record in records if tag in record.tags]
        if difficulty is not None:
            records = [record for record in records if record.difficulty == difficulty]
        if search:
            needle = search.lower()
            records = [
                record
                for record in records
                if needle in record.email.lower()
                or needle in record.expected_summary.lower()
                or needle in record.id.lower()
            ]
        total = len(records)
        return records[offset : offset + limit], total

    def get_record(self, record_id: str) -> EmailRecord:
        """Retrieve one golden dataset record.

        Args:
            record_id: The record identifier to retrieve, e.g. 'email-001'.

        Returns:
            The matching `EmailRecord`.

        Raises:
            DatasetNotFoundError: If no record with that id exists.
        """
        return self._dataset_loader.get_by_id(record_id)

    def statistics(self) -> DatasetStatistics:
        """Compute health statistics for the full dataset.

        Returns:
            A `DatasetStatistics` snapshot.

        Raises:
            DatasetNotFoundError: If no dataset files are available.
        """
        return self._dataset_loader.statistics()
