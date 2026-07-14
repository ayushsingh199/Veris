"""Dedicated API contract models — request, response, error, pagination, and metadata schemas.

None of these are re-exports of internal domain models
(`RunMetadata`, `RegressionResult`, `EvaluationSummary`, ...). Each router
maps through one of these instead, so the REST contract stays stable even
as internal models evolve.
"""

from __future__ import annotations

from veris.api.schemas.common import (
    ErrorResponse,
    PaginatedResponse,
    PaginationParams,
    ResourceMetadata,
)
from veris.api.schemas.config import ConfigResponse
from veris.api.schemas.evaluations import (
    EvaluationRequest,
    EvaluationResponse,
    MetricResultResponse,
)
from veris.api.schemas.health import HealthResponse, ReadinessCheck, ReadyResponse, VersionResponse
from veris.api.schemas.notifications import NotificationTestRequest, NotificationTestResponse
from veris.api.schemas.pipeline import PipelineRunRequest, PipelineRunResponse
from veris.api.schemas.regressions import MetricDeltaResponse, RegressionDetail, RegressionSummary
from veris.api.schemas.reports import ReportResponse
from veris.api.schemas.runs import RunDeleteResponse, RunDetail, RunSummary

__all__ = [
    "ConfigResponse",
    "ErrorResponse",
    "EvaluationRequest",
    "EvaluationResponse",
    "HealthResponse",
    "MetricDeltaResponse",
    "MetricResultResponse",
    "NotificationTestRequest",
    "NotificationTestResponse",
    "PaginatedResponse",
    "PaginationParams",
    "PipelineRunRequest",
    "PipelineRunResponse",
    "ReadinessCheck",
    "ReadyResponse",
    "RegressionDetail",
    "RegressionSummary",
    "ReportResponse",
    "ResourceMetadata",
    "RunDeleteResponse",
    "RunDetail",
    "RunSummary",
    "VersionResponse",
]
