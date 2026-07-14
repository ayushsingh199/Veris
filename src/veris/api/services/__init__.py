"""Application services: the only layer routers are allowed to call.

Each service composes existing Veris engines (`EvaluationRunner`,
`RegressionEngine`'s persisted comparisons, `ReportBuilder`,
`NotificationDispatcher`, `EvaluationPipeline`, `RunStore`) — none
duplicate any business logic. Services speak in internal domain models
(`RunMetadata`, `EvaluationResult`, `RegressionResult`, ...) or small
service-local result types; only routers map those into
`veris.api.schemas`.
"""

from __future__ import annotations

from veris.api.services.config_service import ConfigService, ConfigSnapshot
from veris.api.services.evaluation_service import EvaluationService
from veris.api.services.health_service import HealthService, ReadinessResult
from veris.api.services.notification_service import NotificationService
from veris.api.services.pipeline_service import PipelineService
from veris.api.services.regression_service import RegressionService
from veris.api.services.report_service import ReportService
from veris.api.services.run_service import RunService

__all__ = [
    "ConfigService",
    "ConfigSnapshot",
    "EvaluationService",
    "HealthService",
    "NotificationService",
    "PipelineService",
    "ReadinessResult",
    "RegressionService",
    "ReportService",
    "RunService",
]
