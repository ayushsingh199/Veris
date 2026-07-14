"""DI providers for every application service.

Each service is constructed fresh per request from cheap arguments —
never a global singleton — while the expensive, stateful resources they
wrap (`RunStore`, `NotificationDispatcher`, `EvaluationPipeline`,
`ReportBuilder`) are read from `app.state`, built once when the app
itself was created.
"""

from __future__ import annotations

from fastapi import Depends, Request

from veris.api.dependencies.cache import get_cache
from veris.api.dependencies.content import get_dataset_loader, get_prompt_loader
from veris.api.dependencies.notifications import get_notification_dispatcher
from veris.api.dependencies.pipeline import get_evaluation_pipeline
from veris.api.dependencies.storage import get_comparison_repository, get_run_store
from veris.api.services.config_service import ConfigService
from veris.api.services.dataset_service import DatasetService
from veris.api.services.evaluation_service import EvaluationService
from veris.api.services.health_service import HealthService
from veris.api.services.notification_service import NotificationService
from veris.api.services.pipeline_service import PipelineService
from veris.api.services.prompt_service import PromptService
from veris.api.services.regression_service import RegressionService
from veris.api.services.report_service import ReportService
from veris.api.services.run_service import RunService
from veris.cache.cache import Cache
from veris.evaluation.runner import EvaluationRunner
from veris.golden_dataset.loader import GoldenDatasetLoader
from veris.notifications.config import NotificationConfig
from veris.notifications.dispatcher import NotificationDispatcher
from veris.pipeline.evaluation_pipeline import EvaluationPipeline
from veris.prompts.loader import PromptLoader
from veris.regression.repository import ComparisonRepository
from veris.reporting.builder import ReportBuilder
from veris.storage.run_store import RunStore


def get_health_service(run_store: RunStore | None = Depends(get_run_store)) -> HealthService:
    """Build a `HealthService` for this request.

    Args:
        run_store: The app's configured `RunStore`, if any.

    Returns:
        A `HealthService`.
    """
    return HealthService(run_store)


def get_run_service(run_store: RunStore | None = Depends(get_run_store)) -> RunService:
    """Build a `RunService` for this request.

    Args:
        run_store: The app's configured `RunStore`, if any.

    Returns:
        A `RunService`.
    """
    return RunService(run_store)


def get_evaluation_service(
    request: Request, run_store: RunStore | None = Depends(get_run_store)
) -> EvaluationService:
    """Build an `EvaluationService` for this request.

    Args:
        request: The current request, used to reach the app's `EvaluationRunner`.
        run_store: The app's configured `RunStore`, if any.

    Returns:
        An `EvaluationService`.
    """
    runner: EvaluationRunner = request.app.state.evaluation_runner
    return EvaluationService(runner, run_store)


def get_regression_service(
    comparison_repository: ComparisonRepository | None = Depends(get_comparison_repository),
) -> RegressionService:
    """Build a `RegressionService` for this request.

    Args:
        comparison_repository: The app's configured `ComparisonRepository`, if any.

    Returns:
        A `RegressionService`.
    """
    return RegressionService(comparison_repository)


def get_report_service(
    request: Request,
    run_store: RunStore | None = Depends(get_run_store),
    comparison_repository: ComparisonRepository | None = Depends(get_comparison_repository),
) -> ReportService:
    """Build a `ReportService` for this request.

    Args:
        request: The current request, used to reach the app's `ReportBuilder`/settings.
        run_store: The app's configured `RunStore`, if any.
        comparison_repository: The app's configured `ComparisonRepository`, if any.

    Returns:
        A `ReportService`.
    """
    report_builder: ReportBuilder = request.app.state.report_builder
    output_dir: str = request.app.state.settings.reports_output_dir
    return ReportService(
        run_store=run_store,
        comparison_repository=comparison_repository,
        report_builder=report_builder,
        output_dir=output_dir,
    )


def get_notification_service(
    dispatcher: NotificationDispatcher | None = Depends(get_notification_dispatcher),
) -> NotificationService:
    """Build a `NotificationService` for this request.

    Args:
        dispatcher: The app's configured `NotificationDispatcher`, if any.

    Returns:
        A `NotificationService`.
    """
    return NotificationService(dispatcher)


def get_pipeline_service(
    pipeline: EvaluationPipeline = Depends(get_evaluation_pipeline),
) -> PipelineService:
    """Build a `PipelineService` for this request.

    Args:
        pipeline: The app's composed `EvaluationPipeline`.

    Returns:
        A `PipelineService`.
    """
    return PipelineService(pipeline)


def get_config_service(
    request: Request,
    run_store: RunStore | None = Depends(get_run_store),
    cache: Cache = Depends(get_cache),
) -> ConfigService:
    """Build a `ConfigService` for this request.

    Args:
        request: The current request, used to reach app-wide settings.
        run_store: The app's configured `RunStore`, if any — determines
            `storage_backend_configured`.
        cache: The app's configured `Cache`, used to avoid rebuilding the
            snapshot on every call.

    Returns:
        A `ConfigService`.
    """
    notification_config: NotificationConfig = request.app.state.notification_config
    return ConfigService(
        auth_mode=request.app.state.settings.auth_mode,
        storage_configured=run_store is not None,
        notification_config=notification_config,
        cache=cache,
    )


def get_prompt_service(prompt_loader: PromptLoader = Depends(get_prompt_loader)) -> PromptService:
    """Build a `PromptService` for this request.

    Args:
        prompt_loader: The app's configured `PromptLoader`.

    Returns:
        A `PromptService`.
    """
    return PromptService(prompt_loader)


def get_dataset_service(
    dataset_loader: GoldenDatasetLoader = Depends(get_dataset_loader),
) -> DatasetService:
    """Build a `DatasetService` for this request.

    Args:
        dataset_loader: The app's configured `GoldenDatasetLoader`.

    Returns:
        A `DatasetService`.
    """
    return DatasetService(dataset_loader)
