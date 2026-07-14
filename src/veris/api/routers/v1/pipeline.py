"""CI/CD pipeline endpoint. Runs as a background task (Part J): a full
evaluate/compare/persist/report/notify run can take a while, and there is
no reason to hold the HTTP connection open for it — poll `GET /runs` for
the resulting run once it completes.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, status

from veris.api.auth import require_authentication
from veris.api.dependencies.metrics import get_metrics
from veris.api.dependencies.services import get_pipeline_service
from veris.api.metrics import Metrics
from veris.api.schemas.pipeline import PipelineRunRequest, PipelineRunResponse
from veris.api.services.pipeline_service import PipelineService
from veris.evaluation.models import EvaluationTask
from veris.pipeline.models import PipelineContext

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/pipeline", tags=["pipeline"], dependencies=[Depends(require_authentication)]
)


@router.post(
    "/run",
    response_model=PipelineRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue a CI/CD pipeline run",
)
async def run_pipeline(
    payload: PipelineRunRequest,
    background_tasks: BackgroundTasks,
    service: PipelineService = Depends(get_pipeline_service),
    metrics: Metrics = Depends(get_metrics),
) -> PipelineRunResponse:
    """Queue a full evaluate/compare/persist/report/notify pipeline run.

    Args:
        payload: The task/branch/commit to evaluate.
        background_tasks: Used to run the pipeline after responding.
        service: Injected `PipelineService`.
        metrics: Injected Prometheus metric bundle.

    Returns:
        The `PipelineRunResponse` acknowledging the run was queued.
    """
    task = EvaluationTask(
        task_name=payload.task_name,
        description=f"API-triggered pipeline run for {payload.branch}@{payload.commit_sha}",
        prompt_version=payload.prompt_version,
        dataset_version=payload.dataset_version,
        provider=payload.provider,
        model=payload.model,
        metrics=payload.metrics,
    )
    context = PipelineContext(
        task=task, branch=payload.branch, commit_sha=payload.commit_sha, pr_number=payload.pr_number
    )
    background_tasks.add_task(_run_and_track, service, context, metrics)
    return PipelineRunResponse(
        queued=True,
        branch=payload.branch,
        commit_sha=payload.commit_sha,
        task_name=payload.task_name,
        message=(
            f"Pipeline run queued. Poll GET /api/v1/runs?task_name={payload.task_name} "
            "for the resulting run."
        ),
    )


async def _run_and_track(
    service: PipelineService, context: PipelineContext, metrics: Metrics
) -> None:
    """Run the pipeline while the active-evaluations gauge reflects it.

    Args:
        service: The `PipelineService` to run.
        context: The pipeline context to evaluate.
        metrics: The Prometheus metric bundle to update.
    """
    metrics.active_evaluations.inc()
    try:
        await service.run(context)
    finally:
        metrics.active_evaluations.dec()
