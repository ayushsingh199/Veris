"""Application-level golden dataset loading service: cache, filter, sample, analyze."""

from __future__ import annotations

import logging
import random

from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.golden_dataset.models import Difficulty, EmailRecord
from veris.golden_dataset.repository import GoldenDatasetRepository
from veris.golden_dataset.statistics import DatasetStatistics, compute_statistics

_LOGGER = logging.getLogger(__name__)


class GoldenDatasetLoader:
    """Loads golden dataset records through an injected `GoldenDatasetRepository`.

    Adds an in-memory cache, filtering, sampling, and statistics on top of
    whatever storage-specific `GoldenDatasetRepository` implementation it is
    given. Mirrors `veris.prompts.loader.PromptLoader`.
    """

    def __init__(self, repository: GoldenDatasetRepository) -> None:
        """Initialize the loader.

        Args:
            repository: The storage adapter used to fetch dataset records.
        """
        self._repository = repository
        self._all_cache: list[EmailRecord] | None = None
        self._id_cache: dict[str, EmailRecord] = {}

    def load_all(self) -> list[EmailRecord]:
        """Load (and cache) every record in the dataset.

        Returns:
            All `EmailRecord` instances.

        Raises:
            DatasetNotFoundError: If no dataset files are available.
            DuplicateRecordError: If two records share the same id.
        """
        if self._all_cache is not None:
            _LOGGER.debug("Cache hit for full dataset (%d records)", len(self._all_cache))
            return self._all_cache

        _LOGGER.info("Loading golden dataset")
        try:
            records = self._repository.get_all()
        except DatasetNotFoundError:
            _LOGGER.exception("Failed to load golden dataset")
            raise
        self._all_cache = records
        _LOGGER.info("Loaded %d golden dataset records", len(records))
        return records

    def get_by_id(self, record_id: str) -> EmailRecord:
        """Load a single record by id, using the cache when possible.

        Args:
            record_id: The record identifier to load, e.g. 'email-001'.

        Returns:
            The requested `EmailRecord`.

        Raises:
            DatasetNotFoundError: If no record with that id exists.
        """
        if record_id in self._id_cache:
            _LOGGER.debug("Cache hit for record id=%s", record_id)
            return self._id_cache[record_id]

        _LOGGER.info("Loading golden dataset record: id=%s", record_id)
        try:
            record = self._repository.get_by_id(record_id)
        except DatasetNotFoundError:
            _LOGGER.exception("Failed to load golden dataset record: id=%s", record_id)
            raise
        self._id_cache[record_id] = record
        return record

    def filter_by_tag(self, tag: str) -> list[EmailRecord]:
        """Return all cached records carrying the given tag.

        Args:
            tag: The tag to filter by, e.g. 'sarcasm'.

        Returns:
            The matching records, in dataset order.
        """
        records = [record for record in self.load_all() if tag in record.tags]
        _LOGGER.info("Filtered dataset by tag=%s -> %d records", tag, len(records))
        return records

    def filter_by_difficulty(self, difficulty: Difficulty) -> list[EmailRecord]:
        """Return all records at the given difficulty level.

        Args:
            difficulty: One of 'easy', 'medium', 'hard'.

        Returns:
            The matching records, in dataset order.
        """
        records = [record for record in self.load_all() if record.difficulty == difficulty]
        _LOGGER.info("Filtered dataset by difficulty=%s -> %d records", difficulty, len(records))
        return records

    def sample(self, n: int, *, seed: int | None = None) -> list[EmailRecord]:
        """Randomly sample `n` records without replacement.

        Args:
            n: Number of records to sample.
            seed: Optional seed for reproducible sampling.

        Returns:
            `n` distinct records, in random order.

        Raises:
            ValueError: If `n` is negative or exceeds the dataset size.
        """
        records = self.load_all()
        if n < 0:
            raise ValueError(f"n must not be negative, got {n}")
        if n > len(records):
            raise ValueError(f"cannot sample {n} records from a dataset of {len(records)}")

        sampled = random.Random(seed).sample(records, n)
        _LOGGER.info("Sampled %d records (seed=%s)", n, seed)
        return sampled

    def statistics(self) -> DatasetStatistics:
        """Compute health statistics for the full dataset.

        Returns:
            A `DatasetStatistics` snapshot.
        """
        stats = compute_statistics(self.load_all())
        _LOGGER.info(
            "Dataset statistics: total=%d health_score=%.4f",
            stats.total_records,
            stats.health_score,
        )
        return stats
