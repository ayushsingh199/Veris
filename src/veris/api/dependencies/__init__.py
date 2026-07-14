"""FastAPI dependency-injection providers (Part E).

Every provider reads from `request.app.state`, populated once when the
app was created (see `veris.api.app.create_app`) — never from a
module-level global, so each app instance (production, or a fresh one
per test) is fully isolated and independently overridable via
`app.dependency_overrides`.
"""

from __future__ import annotations

from veris.api.dependencies.cache import get_cache
from veris.api.dependencies.common import get_resource_metadata
from veris.api.dependencies.content import get_dataset_loader, get_prompt_loader
from veris.api.dependencies.logging import get_request_logger
from veris.api.dependencies.metrics import get_metrics
from veris.api.dependencies.notifications import get_notification_dispatcher
from veris.api.dependencies.pipeline import get_evaluation_pipeline
from veris.api.dependencies.services import (
    get_config_service,
    get_dataset_service,
    get_evaluation_service,
    get_health_service,
    get_notification_service,
    get_pipeline_service,
    get_prompt_service,
    get_regression_service,
    get_report_service,
    get_run_service,
)
from veris.api.dependencies.settings import get_api_settings
from veris.api.dependencies.storage import get_comparison_repository, get_run_store

__all__ = [
    "get_api_settings",
    "get_cache",
    "get_comparison_repository",
    "get_config_service",
    "get_dataset_loader",
    "get_dataset_service",
    "get_evaluation_pipeline",
    "get_evaluation_service",
    "get_health_service",
    "get_metrics",
    "get_notification_dispatcher",
    "get_notification_service",
    "get_pipeline_service",
    "get_prompt_loader",
    "get_prompt_service",
    "get_regression_service",
    "get_report_service",
    "get_request_logger",
    "get_resource_metadata",
    "get_run_service",
    "get_run_store",
]
