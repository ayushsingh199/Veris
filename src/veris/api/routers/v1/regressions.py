"""Regression comparison resource endpoints: list, get."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_regression_service
from veris.api.schemas.common import PaginatedResponse
from veris.api.schemas.regressions import MetricDeltaResponse, RegressionDetail, RegressionSummary
from veris.api.services.regression_service import RegressionService
from veris.regression.reports import RegressionResult

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/regressions", tags=["regressions"], dependencies=[Depends(require_authentication)]
)


def _to_summary(comparison_id: str, result: RegressionResult) -> RegressionSummary:
    """Map a `RegressionResult` domain model to its API list-view schema.

    Args:
        comparison_id: The comparison's persisted identifier.
        result: The domain model to map.

    Returns:
        The mapped `RegressionSummary`.
    """
    summary = result.summary
    return RegressionSummary(
        comparison_id=comparison_id,
        baseline_run_id=summary.baseline_run_id,
        candidate_run_id=summary.candidate_run_id,
        task_name=summary.task_name,
        overall_severity=summary.overall_severity,
        rules_passed=summary.rules_passed,
        rules_failed=summary.rules_failed,
        overall_regression_score=summary.overall_regression_score,
        compared_at=summary.compared_at,
    )


def _to_detail(comparison_id: str, result: RegressionResult) -> RegressionDetail:
    """Map a `RegressionResult` domain model to its API detail-view schema.

    Args:
        comparison_id: The comparison's persisted identifier.
        result: The domain model to map.

    Returns:
        The mapped `RegressionDetail`.
    """
    comparison = result.comparison
    return RegressionDetail(
        **_to_summary(comparison_id, result).model_dump(),
        metric_deltas={
            name: MetricDeltaResponse(
                metric_name=delta.metric_name,
                baseline_value=delta.baseline_value,
                candidate_value=delta.candidate_value,
                delta=delta.delta,
                percent_change=delta.percent_change,
            )
            for name, delta in comparison.metric_deltas.items()
        },
        new_failures=comparison.new_failures,
        resolved_failures=comparison.resolved_failures,
    )


@router.get(
    "", response_model=PaginatedResponse[RegressionSummary], summary="List regression comparisons"
)
async def list_regressions(
    task_name: str | None = Query(default=None, description="Filter by task name."),
    severity: str | None = Query(default=None, description="Filter by overall severity."),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: RegressionService = Depends(get_regression_service),
) -> PaginatedResponse[RegressionSummary]:
    """List persisted regression comparisons, optionally filtered.

    Args:
        task_name: Only comparisons for this task name, if given.
        severity: Only comparisons with this overall severity, if given.
        limit: Maximum number of comparisons to return.
        offset: Number of comparisons to skip before collecting results.
        service: Injected `RegressionService`.

    Returns:
        A page of `RegressionSummary` items.
    """
    page, total = service.list_regressions(
        task_name=task_name, severity=severity, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=[_to_summary(cid, result) for cid, result in page],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{comparison_id}", response_model=RegressionDetail, summary="Get a regression comparison"
)
async def get_regression(
    comparison_id: str, service: RegressionService = Depends(get_regression_service)
) -> RegressionDetail:
    """Retrieve one persisted comparison.

    Args:
        comparison_id: The comparison identifier to look up.
        service: Injected `RegressionService`.

    Returns:
        The `RegressionDetail`.
    """
    result = service.get_regression(comparison_id)
    return _to_detail(comparison_id, result)
