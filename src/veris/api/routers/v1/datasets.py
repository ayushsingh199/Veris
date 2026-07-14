"""Golden dataset resource endpoints: list records, get one, statistics."""

from __future__ import annotations

import logging
from typing import cast

from fastapi import APIRouter, Depends, Query

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_dataset_service
from veris.api.schemas.common import PaginatedResponse
from veris.api.schemas.datasets import DatasetRecordResponse, DatasetStatisticsResponse
from veris.api.services.dataset_service import DatasetService
from veris.golden_dataset.models import Difficulty, EmailRecord

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/datasets", tags=["datasets"], dependencies=[Depends(require_authentication)]
)

_VALID_DIFFICULTIES = ("easy", "medium", "hard")


def _to_response(record: EmailRecord) -> DatasetRecordResponse:
    """Map an `EmailRecord` domain model to its API response schema.

    Args:
        record: The domain model to map.

    Returns:
        The mapped `DatasetRecordResponse`.
    """
    return DatasetRecordResponse(
        id=record.id,
        email=record.email,
        expected_category=str(record.expected_category),
        expected_summary=record.expected_summary,
        difficulty=record.difficulty,
        notes=record.notes,
        tags=record.tags,
        created_at=record.created_at,
        dataset_version=record.dataset_version,
    )


@router.get(
    "/records",
    response_model=PaginatedResponse[DatasetRecordResponse],
    summary="List golden dataset records",
)
async def list_records(
    tag: str | None = Query(default=None, description="Filter by tag."),
    difficulty: str | None = Query(
        default=None, description="Filter by difficulty: easy, medium, or hard."
    ),
    search: str | None = Query(
        default=None, description="Case-insensitive substring match against email/summary/id."
    ),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: DatasetService = Depends(get_dataset_service),
) -> PaginatedResponse[DatasetRecordResponse]:
    """List golden dataset records, optionally filtered.

    Args:
        tag: Only records carrying this tag, if given.
        difficulty: Only records at this difficulty, if given.
        search: A substring to match, if given.
        limit: Maximum number of records to return.
        offset: Number of matching records to skip before collecting results.
        service: Injected `DatasetService`.

    Returns:
        A page of `DatasetRecordResponse` items.
    """
    resolved_difficulty = (
        cast(Difficulty, difficulty) if difficulty in _VALID_DIFFICULTIES else None
    )
    page, total = service.list_records(
        tag=tag, difficulty=resolved_difficulty, search=search, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[_to_response(record) for record in page], total=total, limit=limit, offset=offset
    )


@router.get(
    "/statistics", response_model=DatasetStatisticsResponse, summary="Get dataset health statistics"
)
async def get_statistics(
    service: DatasetService = Depends(get_dataset_service),
) -> DatasetStatisticsResponse:
    """Compute health statistics for the full golden dataset.

    Args:
        service: Injected `DatasetService`.

    Returns:
        The `DatasetStatisticsResponse`.
    """
    stats = service.statistics()
    return DatasetStatisticsResponse(
        total_records=stats.total_records,
        category_distribution=stats.category_distribution,
        difficulty_distribution=stats.difficulty_distribution,
        tag_distribution=stats.tag_distribution,
        duplicate_ids=list(stats.duplicate_ids),
        records_missing_notes=stats.records_missing_notes,
        health_score=stats.health_score,
    )


@router.get(
    "/records/{record_id}", response_model=DatasetRecordResponse, summary="Get a dataset record"
)
async def get_record(
    record_id: str, service: DatasetService = Depends(get_dataset_service)
) -> DatasetRecordResponse:
    """Retrieve one golden dataset record.

    Args:
        record_id: The record identifier to retrieve, e.g. 'email-001'.
        service: Injected `DatasetService`.

    Returns:
        The `DatasetRecordResponse`.
    """
    return _to_response(service.get_record(record_id))
