"""Tests for GoldenDatasetValidator cross-record validation."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from veris.golden_dataset.exceptions import DatasetValidationError, DuplicateRecordError
from veris.golden_dataset.models import EmailRecord
from veris.golden_dataset.validator import GoldenDatasetValidator


def _make_record(record_id: str, *, version: str = "v1") -> EmailRecord:
    return EmailRecord(
        id=record_id,
        email="Test email body.",
        expected_category="billing",
        expected_summary="A test summary.",
        difficulty="easy",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        dataset_version=version,
    )


def test_validate_unique_ids_passes_for_distinct_ids() -> None:
    """No error is raised when every record has a distinct id."""
    validator = GoldenDatasetValidator()
    records = [_make_record("email-001"), _make_record("email-002")]

    validator.validate_unique_ids(records)  # should not raise


def test_validate_unique_ids_raises_for_duplicates() -> None:
    """A DuplicateRecordError is raised when two records share an id."""
    validator = GoldenDatasetValidator()
    records = [_make_record("email-001"), _make_record("email-001")]

    with pytest.raises(DuplicateRecordError, match="email-001"):
        validator.validate_unique_ids(records)


def test_validate_filename_matches_version_passes(tmp_path: Path) -> None:
    """No error is raised when the filename stem matches every record's version."""
    validator = GoldenDatasetValidator()
    path = tmp_path / "v1.json"
    records = [_make_record("email-001"), _make_record("email-002")]

    validator.validate_filename_matches_version(path, records)  # should not raise


def test_validate_filename_matches_version_raises_on_mismatch(tmp_path: Path) -> None:
    """A DatasetValidationError is raised when filename and version disagree."""
    validator = GoldenDatasetValidator()
    path = tmp_path / "v2.json"
    records = [_make_record("email-001", version="v1")]

    with pytest.raises(DatasetValidationError, match=r"v2\.json"):
        validator.validate_filename_matches_version(path, records)


def test_validate_filename_matches_version_raises_on_mixed_versions(tmp_path: Path) -> None:
    """A DatasetValidationError is raised when records in one file disagree on version."""
    validator = GoldenDatasetValidator()
    path = tmp_path / "v1.json"
    records = [_make_record("email-001", version="v1"), _make_record("email-002", version="v2")]

    with pytest.raises(DatasetValidationError, match="mixed"):
        validator.validate_filename_matches_version(path, records)


def test_validate_filename_matches_version_handles_empty_records(tmp_path: Path) -> None:
    """An empty record list is a no-op — nothing to validate."""
    validator = GoldenDatasetValidator()
    path = tmp_path / "v1.json"

    validator.validate_filename_matches_version(path, [])  # should not raise
