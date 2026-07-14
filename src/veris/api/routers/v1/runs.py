"""Run resource endpoints: list, get, delete."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_run_service
from veris.api.schemas.common import PaginatedResponse
from veris.api.schemas.runs import (
    PredictionRecordResponse,
    RunDeleteResponse,
    RunDetail,
    RunSummary,
)
from veris.api.services.run_service import RunService
from veris.evaluation.models import PredictionRecord
from veris.regression.models import RunMetadata

_LOGGER = logging.getLogger(__name__)

router = APIRouter(prefix="/runs", tags=["runs"], dependencies=[Depends(require_authentication)])


def _to_summary(metadata: RunMetadata) -> RunSummary:
    """Map a `RunMetadata` domain model to its API list-view schema.

    Args:
        metadata: The domain model to map.

    Returns:
        The mapped `RunSummary`.
    """
    return RunSummary(
        run_id=metadata.run_id,
        task_name=metadata.task_name,
        model=metadata.model,
        provider=metadata.provider,
        started_at=metadata.started_at,
        completed_at=metadata.completed_at,
        total_records=metadata.total_records,
        successful_predictions=metadata.successful_predictions,
        failed_predictions=metadata.failed_predictions,
        metric_values=metadata.metric_values,
        labels=metadata.labels,
    )


def _to_detail(metadata: RunMetadata) -> RunDetail:
    """Map a `RunMetadata` domain model to its API detail-view schema.

    Args:
        metadata: The domain model to map.

    Returns:
        The mapped `RunDetail`.
    """
    return RunDetail(
        **_to_summary(metadata).model_dump(),
        artifact_dir=metadata.artifact_dir,
        prompt_version=metadata.prompt_version,
        dataset_version=metadata.dataset_version,
        schema_version=metadata.schema_version,
        created_at=metadata.created_at,
        updated_at=metadata.updated_at,
    )


@router.get("", response_model=PaginatedResponse[RunSummary], summary="List runs")
async def list_runs(
    task_name: str | None = Query(default=None, description="Filter by task name."),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: RunService = Depends(get_run_service),
) -> PaginatedResponse[RunSummary]:
    """List persisted runs, optionally filtered by task.

    Args:
        task_name: Only return runs for this task name, if given.
        limit: Maximum number of runs to return.
        offset: Number of runs to skip before collecting results.
        service: Injected `RunService`.

    Returns:
        A page of `RunSummary` items.
    """
    page, total = service.list_runs(task_name=task_name, limit=limit, offset=offset)
    return PaginatedResponse(
        items=[_to_summary(metadata) for metadata in page], total=total, limit=limit, offset=offset
    )


@router.get("/{run_id}", response_model=RunDetail, summary="Get a run")
async def get_run(run_id: str, service: RunService = Depends(get_run_service)) -> RunDetail:
    """Retrieve one run's full metadata.

    Args:
        run_id: The run identifier to look up.
        service: Injected `RunService`.

    Returns:
        The `RunDetail`.
    """
    return _to_detail(service.get_run(run_id))


def _to_prediction_response(prediction: PredictionRecord) -> PredictionRecordResponse:
    """Map a `PredictionRecord` domain model to its API response schema.

    Args:
        prediction: The domain model to map.

    Returns:
        The mapped `PredictionRecordResponse`.
    """
    return PredictionRecordResponse(
        record_id=prediction.record_id,
        input=prediction.input,
        expected_output=prediction.expected_output,
        actual_output=prediction.actual_output,
        error=prediction.error,
        latency_ms=prediction.latency_ms,
        input_tokens=prediction.input_tokens,
        output_tokens=prediction.output_tokens,
        total_tokens=prediction.total_tokens,
        estimated_cost=prediction.estimated_cost,
        timestamp=prediction.timestamp,
    )


@router.get(
    "/{run_id}/predictions",
    response_model=list[PredictionRecordResponse],
    summary="Get a run's per-record predictions",
)
async def get_run_predictions(
    run_id: str, service: RunService = Depends(get_run_service)
) -> list[PredictionRecordResponse]:
    """Retrieve every per-record prediction persisted with a run.

    Args:
        run_id: The run identifier to look up.
        service: Injected `RunService`.

    Returns:
        The run's `PredictionRecordResponse` list.
    """
    return [_to_prediction_response(prediction) for prediction in service.get_predictions(run_id)]


@router.delete("/{run_id}", response_model=RunDeleteResponse, summary="Delete a run")
async def delete_run(
    run_id: str, service: RunService = Depends(get_run_service)
) -> RunDeleteResponse:
    """Delete a run and everything that belongs to it.

    Args:
        run_id: The run identifier to delete.
        service: Injected `RunService`.

    Returns:
        The `RunDeleteResponse`.
    """
    service.delete_run(run_id)
    return RunDeleteResponse(run_id=run_id, deleted=True)
