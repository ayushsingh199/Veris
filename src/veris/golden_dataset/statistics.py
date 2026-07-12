"""Golden dataset health statistics: distributions, duplicates, and a health score."""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import dataclass

from veris.golden_dataset.models import EmailRecord

_LOGGER = logging.getLogger(__name__)

_DUPLICATE_PENALTY_WEIGHT = 0.6
_MISSING_NOTES_PENALTY_WEIGHT = 0.1


@dataclass(frozen=True)
class DatasetStatistics:
    """A computed health snapshot of a golden dataset."""

    total_records: int
    category_distribution: dict[str, int]
    difficulty_distribution: dict[str, int]
    tag_distribution: dict[str, int]
    duplicate_ids: tuple[str, ...]
    records_missing_notes: int
    health_score: float


def compute_statistics(records: list[EmailRecord]) -> DatasetStatistics:
    """Compute distributions and a health score for a set of records.

    Args:
        records: The records to analyze. May contain duplicate ids (this
            function detects and reports them rather than assuming the
            caller has already validated uniqueness).

    Returns:
        A `DatasetStatistics` snapshot.
    """
    total = len(records)
    id_counts = Counter(record.id for record in records)
    duplicate_ids = tuple(sorted(record_id for record_id, count in id_counts.items() if count > 1))

    category_distribution: dict[str, int] = dict(
        Counter(str(record.expected_category) for record in records)
    )
    difficulty_distribution: dict[str, int] = dict(
        Counter(str(record.difficulty) for record in records)
    )

    tag_distribution: Counter[str] = Counter()
    for record in records:
        tag_distribution.update(record.tags)

    records_missing_notes = sum(1 for record in records if not record.notes.strip())

    health_score = _compute_health_score(
        total=total,
        duplicate_count=len(duplicate_ids),
        missing_notes=records_missing_notes,
    )

    _LOGGER.info(
        "Computed dataset statistics: total=%d duplicates=%d health_score=%.4f",
        total,
        len(duplicate_ids),
        health_score,
    )
    return DatasetStatistics(
        total_records=total,
        category_distribution=category_distribution,
        difficulty_distribution=difficulty_distribution,
        tag_distribution=dict(tag_distribution),
        duplicate_ids=duplicate_ids,
        records_missing_notes=records_missing_notes,
        health_score=health_score,
    )


def _compute_health_score(*, total: int, duplicate_count: int, missing_notes: int) -> float:
    """Combine dataset defects into a single health score in `[0.0, 1.0]`.

    Args:
        total: Total number of records analyzed.
        duplicate_count: Number of distinct ids that appear more than once.
        missing_notes: Number of records with blank `notes`.

    Returns:
        A health score where 1.0 is a defect-free dataset and 0.0 is
        maximally penalized (or the dataset is empty).
    """
    if total == 0:
        return 0.0
    duplicate_penalty = (duplicate_count / total) * _DUPLICATE_PENALTY_WEIGHT
    missing_notes_penalty = (missing_notes / total) * _MISSING_NOTES_PENALTY_WEIGHT
    score = 1.0 - duplicate_penalty - missing_notes_penalty
    return max(0.0, min(1.0, round(score, 4)))
