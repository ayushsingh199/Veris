"""`create_app()`: the FastAPI application factory — the only place FastAPI is wired up.

Everything this factory builds (run store, dispatcher, pipeline, auth,
metrics) is attached to this specific `app.state`, not a module-level
global (Part E) — a second call to `create_app()` (every test does this)
produces a fully independent instance.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from prometheus_client import CollectorRegistry

from veris.api.auth.api_key import APIKeyAuthenticator
from veris.api.auth.authenticator import Authenticator
from veris.api.auth.noop import NoOpAuthenticator
from veris.api.config import APISettings, get_api_settings
from veris.api.exceptions import register_exception_handlers
from veris.api.metrics import create_metrics
from veris.api.middleware import (
    ObservabilityMiddleware,
    RequestIDMiddleware,
    SecurityHeadersMiddleware,
)
from veris.api.routers import api_router
from veris.cache import create_default_cache
from veris.evaluation.runner import EvaluationRunner
from veris.golden_dataset import create_default_dataset_loader
from veris.notifications import create_default_dispatcher
from veris.notifications.config import NotificationConfig
from veris.pipeline import PipelineConfig, create_default_evaluation_pipeline
from veris.prompts import create_default_prompt_loader
from veris.reporting.builder import ReportBuilder
from veris.storage import create_default_run_store
from veris.storage.sqlite import SQLiteRunStore

_LOGGER = logging.getLogger(__name__)

_TAGS_METADATA = [
    {"name": "health", "description": "Liveness, readiness, and version endpoints."},
    {"name": "runs", "description": "Browse and manage persisted evaluation runs."},
    {"name": "evaluations", "description": "Trigger and retrieve evaluation runs."},
    {"name": "regressions", "description": "Browse persisted baseline-vs-candidate comparisons."},
    {"name": "reports", "description": "Generate and download HTML evaluation reports."},
    {"name": "notifications", "description": "Test the notification platform."},
    {"name": "pipeline", "description": "Trigger the full CI/CD evaluation pipeline."},
    {"name": "config", "description": "Inspect sanitized runtime configuration."},
    {"name": "prompts", "description": "Browse versioned prompts."},
    {"name": "datasets", "description": "Browse the golden dataset."},
    {"name": "observability", "description": "Prometheus metrics."},
]


def create_app(settings: APISettings | None = None) -> FastAPI:
    """Build a fully configured Veris FastAPI application.

    Args:
        settings: The API settings to configure this instance with.
            Defaults to `get_api_settings()` (environment-driven).

    Returns:
        A ready-to-serve `FastAPI` app, with state, middleware, routers,
        and exception handlers all wired up.
    """
    resolved_settings = settings or get_api_settings()
    app = FastAPI(
        title=resolved_settings.title,
        description=resolved_settings.description,
        version=resolved_settings.version,
        openapi_tags=_TAGS_METADATA,
        generate_unique_id_function=lambda route: route.name,
        lifespan=_lifespan,
    )

    _configure_state(app, resolved_settings)
    _configure_middleware(app, resolved_settings)
    app.include_router(api_router)
    register_exception_handlers(app)

    _LOGGER.info(
        "Veris API created: version=%s auth_mode=%s",
        resolved_settings.version,
        resolved_settings.auth_mode,
    )
    return app


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Serve requests, then release pooled resources on shutdown (Part B: graceful shutdown).

    Args:
        app: The FastAPI app, with state already configured by `_configure_state`.

    Yields:
        Control to FastAPI for the app's serving lifetime.
    """
    yield
    _LOGGER.info("Veris API shutting down: releasing resources")
    run_store = app.state.run_store
    if isinstance(run_store, SQLiteRunStore):
        run_store.database.dispose()


def _configure_state(app: FastAPI, settings: APISettings) -> None:
    """Build every resource this app's dependencies read from `app.state`.

    Args:
        app: The app to attach state to.
        settings: The settings to build resources from.
    """
    run_store = create_default_run_store(settings.database_url)
    notification_config = NotificationConfig()
    dispatcher = create_default_dispatcher(notification_config)
    evaluation_pipeline = create_default_evaluation_pipeline(
        PipelineConfig(), run_store=run_store, comparison_repository=run_store
    )
    authenticator: Authenticator = (
        APIKeyAuthenticator(settings.api_keys)
        if settings.auth_mode == "api_key"
        else NoOpAuthenticator()
    )
    metrics_registry = CollectorRegistry()

    app.state.settings = settings
    app.state.run_store = run_store
    app.state.notification_config = notification_config
    app.state.notification_dispatcher = dispatcher
    app.state.evaluation_pipeline = evaluation_pipeline
    app.state.evaluation_runner = EvaluationRunner()
    app.state.report_builder = ReportBuilder()
    app.state.authenticator = authenticator
    app.state.metrics_registry = metrics_registry
    app.state.metrics = create_metrics(metrics_registry)
    app.state.cache = create_default_cache()
    app.state.prompt_loader = create_default_prompt_loader()
    app.state.dataset_loader = create_default_dataset_loader()


def _configure_middleware(app: FastAPI, settings: APISettings) -> None:
    """Register every middleware, outermost first (Part G).

    Args:
        app: The app to add middleware to.
        settings: The settings driving CORS/gzip/request-id configuration.
    """
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestIDMiddleware, header_name=settings.request_id_header)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(GZipMiddleware, minimum_size=settings.gzip_minimum_size)
    app.add_middleware(ObservabilityMiddleware, metrics=app.state.metrics)
