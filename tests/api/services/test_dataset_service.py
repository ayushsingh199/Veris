"""Tests for `DatasetService`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from veris.api.services.dataset_service import DatasetService
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.golden_dataset.models import Difficulty, EmailRecord
from veris.golden_dataset.repository import GoldenDatasetRepository


class _FakeDatasetRepository(GoldenDatasetRepository):
    """An in-memory `GoldenDatasetRepository` double."""

    def __init__(self, records: list[EmailRecord]) -> None:
        self._records = records

    def get_all(self) -> list[EmailRecord]:
        return self._records

    def get_by_id(self, record_id: str) -> EmailRecord:
        for record in self._records:
            if record.id == record_id:
                return record
        raise DatasetNotFoundError(f"no such record {record_id!r}")

    def list_versions(self) -> list[str]:
        return sorted({record.dataset_version for record in self._records})


def _make_record(
    record_id: str, *, difficulty: Difficulty, tags: list[str], email: str = "hi"
) -> EmailRecord:
    return EmailRecord(
        id=record_id,
        email=email,
        expected_category="billing",
        expected_summary="a billing question",
        difficulty=difficulty,
        tags=tags,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        dataset_version="v1",
    )


@pytest.fixture
def dataset_service() -> DatasetService:
    """A `DatasetService` backed by three fake records."""
    records = [
        _make_record("email-001", difficulty="easy", tags=["typo"], email="Please refund me"),
        _make_record(
            "email-002", difficulty="hard", tags=["sarcasm"], email="Oh great, another bug"
        ),
        _make_record("email-003", difficulty="hard", tags=["typo", "sarcasm"], email="wat"),
    ]
    return DatasetService(GoldenDatasetLoader(_FakeDatasetRepository(records)))


def test_list_records_returns_everything_by_default(dataset_service: DatasetService) -> None:
    """list_records() with no filters returns every record."""
    page, total = dataset_service.list_records()
    assert total == 3
    assert len(page) == 3


def test_list_records_filters_by_tag(dataset_service: DatasetService) -> None:
    """list_records(tag=...) returns only records carrying that tag."""
    page, total = dataset_service.list_records(tag="sarcasm")
    assert total == 2
    assert {record.id for record in page} == {"email-002", "email-003"}


def test_list_records_filters_by_difficulty(dataset_service: DatasetService) -> None:
    """list_records(difficulty=...) returns only records at that difficulty."""
    _page, total = dataset_service.list_records(difficulty="hard")
    assert total == 2


def test_list_records_filters_by_search(dataset_service: DatasetService) -> None:
    """list_records(search=...) matches case-insensitively against the email text."""
    page, total = dataset_service.list_records(search="refund")
    assert total == 1
    assert page[0].id == "email-001"


def test_list_records_paginates(dataset_service: DatasetService) -> None:
    """limit/offset slice the filtered result set."""
    page, total = dataset_service.list_records(limit=1, offset=1)
    assert total == 3
    assert len(page) == 1
    assert page[0].id == "email-002"


def test_get_record_returns_the_matching_record(dataset_service: DatasetService) -> None:
    """get_record() retrieves the exact requested record."""
    assert dataset_service.get_record("email-002").id == "email-002"


def test_get_record_raises_for_an_unknown_id(dataset_service: DatasetService) -> None:
    """get_record() propagates DatasetNotFoundError for an unknown id."""
    with pytest.raises(DatasetNotFoundError):
        dataset_service.get_record("does-not-exist")


def test_statistics_reports_correct_totals_and_distributions(
    dataset_service: DatasetService,
) -> None:
    """statistics() reflects the fake dataset's actual distribution."""
    stats = dataset_service.statistics()
    assert stats.total_records == 3
    assert stats.difficulty_distribution["hard"] == 2
    assert stats.tag_distribution["sarcasm"] == 2
