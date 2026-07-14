"""Evaluation resource endpoints: run one, retrieve a previous one.

Persistence and report pre-generation both run as background tasks
(Part J) after the response is built — the caller gets the evaluation
result immediately without waiting on a database write or HTML rendering.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, status

from veris.api.auth import require_authentication
from veris.api.dependencies.metrics import get_metrics
from veris.api.dependencies.services import get_evaluation_service, get_report_service
from veris.api.metrics import Metrics
from veris.api.schemas.evaluations import (
    EvaluationRequest,
    EvaluationResponse,
    MetricResultResponse,
)
from veris.api.services.evaluation_service import EvaluationService
from veris.api.services.report_service import ReportService
from veris.evaluation.models import EvaluationTask
from veris.evaluation.results import EvaluationResult

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/evaluations", tags=["evaluations"], dependencies=[Depends(require_authentication)]
)


def _to_response(result: EvaluationResult) -> EvaluationResponse:
    """Map an `EvaluationResult` domain model to its API schema.

    Args:
        result: The domain model to map.

    Returns:
        The mapped `EvaluationResponse`.
    """
    summary = result.summary
    return EvaluationResponse(
        run_id=result.run_id,
        task_name=summary.task_name,
        total_records=summary.total_records,
        successful_predictions=summary.successful_predictions,
        failed_predictions=summary.failed_predictions,
        metrics=[
            MetricResultResponse(metric_name=m.metric_name, value=m.value, details=m.details)
            for m in summary.metrics
        ],
        started_at=summary.started_at,
        completed_at=summary.completed_at,
        duration_seconds=summary.duration_seconds,
    )


@router.post(
    "",
    response_model=EvaluationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run an evaluation",
)
async def create_evaluation(
    payload: EvaluationRequest,
    background_tasks: BackgroundTasks,
    service: EvaluationService = Depends(get_evaluation_service),
    report_service: ReportService = Depends(get_report_service),
    metrics: Metrics = Depends(get_metrics),
) -> EvaluationResponse:
    """Run an evaluation task end-to-end and return its result.

    Args:
        payload: The evaluation to run.
        background_tasks: Used to persist the run and pre-generate its
            report after the response is sent.
        service: Injected `EvaluationService`.
        report_service: Injected `ReportService`.
        metrics: Injected Prometheus metric bundle.

    Returns:
        The `EvaluationResponse`.
    """
    task = EvaluationTask(
        task_name=payload.task_name,
        description=f"API-triggered evaluation for {payload.task_name}",
        prompt_version=payload.prompt_version,
        dataset_version=payload.dataset_version,
        provider=payload.provider,
        model=payload.model,
        metrics=payload.metrics,
        configuration=payload.configuration,
    )
    metrics.active_evaluations.inc()
    try:
        result = await service.run_evaluation(task)
    finally:
        metrics.active_evaluations.dec()

    background_tasks.add_task(service.persist, result)
    background_tasks.add_task(report_service.generate_and_cache, result.run_id)
    return _to_response(result)


@router.get(
    "/{run_id}", response_model=EvaluationResponse, summary="Get a previously run evaluation"
)
async def get_evaluation(
    run_id: str, service: EvaluationService = Depends(get_evaluation_service)
) -> EvaluationResponse:
    """Retrieve a previously run, persisted evaluation.

    Args:
        run_id: The run identifier to look up.
        service: Injected `EvaluationService`.

    Returns:
        The `EvaluationResponse`.
    """
    return _to_response(service.get_evaluation(run_id))
