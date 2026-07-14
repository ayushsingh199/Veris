"""Tests for the /datasets resource endpoints, using a mocked `DatasetService`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from veris.api.dependencies.services import get_dataset_service
from veris.api.services.dataset_service import DatasetService
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.golden_dataset.models import Difficulty, EmailRecord
from veris.golden_dataset.statistics import DatasetStatistics


class _FakeDatasetService(DatasetService):
    """A `DatasetService` double that never touches a real `GoldenDatasetLoader`."""

    def __init__(self, records: list[EmailRecord]) -> None:
        super().__init__(dataset_loader=None)  # type: ignore[arg-type]
        self._records = records

    def list_records(
        self,
        *,
        tag: str | None = None,
        difficulty: Difficulty | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EmailRecord], int]:
        records = self._records
        if tag is not None:
            records = [r for r in records if tag in r.tags]
        if difficulty is not None:
            records = [r for r in records if r.difficulty == difficulty]
        return records[offset : offset + limit], len(records)

    def get_record(self, record_id: str) -> EmailRecord:
        for record in self._records:
            if record.id == record_id:
                return record
        raise DatasetNotFoundError(f"no such record {record_id!r}")

    def statistics(self) -> DatasetStatistics:
        return DatasetStatistics(
            total_records=len(self._records),
            category_distribution={"billing": len(self._records)},
            difficulty_distribution={"easy": len(self._records)},
            tag_distribution={},
            duplicate_ids=(),
            records_missing_notes=0,
            health_score=1.0,
        )


def _make_record(record_id: str) -> EmailRecord:
    return EmailRecord(
        id=record_id,
        email="hello",
        expected_category="billing",
        expected_summary="a billing question",
        difficulty="easy",
        tags=["typo"],
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        dataset_version="v1",
    )


@pytest.fixture
def fake_dataset_service() -> _FakeDatasetService:
    """A fake service seeded with two records."""
    return _FakeDatasetService([_make_record("email-001"), _make_record("email-002")])


def _override(app: FastAPI, service: DatasetService) -> None:
    app.dependency_overrides[get_dataset_service] = lambda: service


def test_list_records_returns_a_paginated_page(
    app: FastAPI, client: TestClient, fake_dataset_service: _FakeDatasetService
) -> None:
    """GET /datasets/records returns a PaginatedResponse envelope."""
    _override(app, fake_dataset_service)
    response = client.get("/api/v1/datasets/records")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


def test_get_record_returns_404_for_an_unknown_id(
    app: FastAPI, client: TestClient, fake_dataset_service: _FakeDatasetService
) -> None:
    """GET /datasets/records/{record_id} returns 404 for an unknown id."""
    _override(app, fake_dataset_service)
    response = client.get("/api/v1/datasets/records/does-not-exist")
    assert response.status_code == 404


def test_get_statistics_returns_the_health_snapshot(
    app: FastAPI, client: TestClient, fake_dataset_service: _FakeDatasetService
) -> None:
    """GET /datasets/statistics returns the computed DatasetStatistics."""
    _override(app, fake_dataset_service)
    response = client.get("/api/v1/datasets/statistics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_records"] == 2
    assert body["health_score"] == 1.0
