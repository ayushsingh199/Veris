"""Tests for compute_statistics: distributions, duplicates, and health score."""

from __future__ import annotations

from datetime import UTC, datetime

from veris.golden_dataset.models import EmailRecord
from veris.golden_dataset.statistics import compute_statistics


def _make_record(
    record_id: str,
    *,
    category: str = "billing",
    difficulty: str = "easy",
    tags: list[str] | None = None,
    notes: str = "",
) -> EmailRecord:
    return EmailRecord(
        id=record_id,
        email="Test email body.",
        expected_category=category,
        expected_summary="A test summary.",
        difficulty=difficulty,
        notes=notes,
        tags=tags or [],
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        dataset_version="v1",
    )


def test_compute_statistics_on_empty_list() -> None:
    """An empty dataset produces zeroed statistics and a 0.0 health score."""
    stats = compute_statistics([])

    assert stats.total_records == 0
    assert stats.category_distribution == {}
    assert stats.health_score == 0.0


def test_category_and_difficulty_distributions() -> None:
    """Category and difficulty counts are tallied correctly."""
    records = [
        _make_record("email-001", category="billing", difficulty="easy"),
        _make_record("email-002", category="billing", difficulty="hard"),
        _make_record("email-003", category="technical", difficulty="easy"),
    ]

    stats = compute_statistics(records)

    assert stats.category_distribution == {"billing": 2, "technical": 1}
    assert stats.difficulty_distribution == {"easy": 2, "hard": 1}


def test_tag_distribution_counts_across_records() -> None:
    """Tags are tallied across all records, not per-record."""
    records = [
        _make_record("email-001", tags=["typo", "short"]),
        _make_record("email-002", tags=["typo"]),
    ]

    stats = compute_statistics(records)

    assert stats.tag_distribution == {"typo": 2, "short": 1}


def test_duplicate_ids_are_detected() -> None:
    """compute_statistics reports duplicate ids without requiring prior validation."""
    records = [
        _make_record("email-001"),
        _make_record("email-001"),
        _make_record("email-002"),
    ]

    stats = compute_statistics(records)

    assert stats.duplicate_ids == ("email-001",)
    assert stats.total_records == 3


def test_records_missing_notes_counts_blank_notes() -> None:
    """Records with blank notes are counted."""
    records = [
        _make_record("email-001", notes=""),
        _make_record("email-002", notes="   "),
        _make_record("email-003", notes="Edge case: sarcasm."),
    ]

    stats = compute_statistics(records)

    assert stats.records_missing_notes == 2


def test_health_score_is_perfect_for_clean_dataset() -> None:
    """A dataset with no duplicates and no missing notes scores 1.0."""
    records = [
        _make_record("email-001", notes="Has notes."),
        _make_record("email-002", notes="Also has notes."),
    ]

    stats = compute_statistics(records)

    assert stats.health_score == 1.0


def test_health_score_decreases_with_duplicates_and_missing_notes() -> None:
    """Duplicates and missing notes lower the health score below 1.0."""
    records = [
        _make_record("email-001", notes=""),
        _make_record("email-001", notes=""),
        _make_record("email-002", notes="Has notes."),
    ]

    stats = compute_statistics(records)

    assert 0.0 <= stats.health_score < 1.0


def test_health_score_never_goes_below_zero() -> None:
    """The health score is clamped at 0.0 even under heavy penalties."""
    records = [_make_record("email-001", notes="") for _ in range(10)]
    # All identical ids -> maximal duplicate penalty; all blank notes -> full missing-notes penalty.

    stats = compute_statistics(records)

    assert stats.health_score >= 0.0
