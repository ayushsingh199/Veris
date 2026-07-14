"""Health, readiness, and version endpoints. Never require authentication."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Response, status

from veris.api.config import API_VERSION, APISettings
from veris.api.dependencies.services import get_health_service
from veris.api.dependencies.settings import get_api_settings
from veris.api.schemas.health import HealthResponse, ReadinessCheck, ReadyResponse, VersionResponse
from veris.api.services.health_service import HealthService
from veris.release import get_release_info

_LOGGER = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
async def get_health(service: HealthService = Depends(get_health_service)) -> HealthResponse:
    """Report whether this process is alive.

    Args:
        service: Injected `HealthService`.

    Returns:
        `HealthResponse(status="ok")`.
    """
    service.check_liveness()
    return HealthResponse()


@router.get("/ready", response_model=ReadyResponse, summary="Readiness probe")
async def get_ready(
    response: Response, service: HealthService = Depends(get_health_service)
) -> ReadyResponse:
    """Report whether this instance can currently serve traffic.

    Args:
        response: Injected so the status code can be set to 503 when not ready.
        service: Injected `HealthService`.

    Returns:
        A `ReadyResponse` describing every dependency checked.
    """
    checks = service.check_readiness()
    is_ready = all(check.healthy for check in checks)
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadyResponse(
        status="ready" if is_ready else "not_ready",
        checks=[ReadinessCheck(name=c.name, healthy=c.healthy, detail=c.detail) for c in checks],
    )


@router.get("/version", response_model=VersionResponse, summary="Build and version info")
async def get_version(settings: APISettings = Depends(get_api_settings)) -> VersionResponse:
    """Report build/version information for this deployment.

    Args:
        settings: Injected `APISettings`.

    Returns:
        The `VersionResponse`.
    """
    release = get_release_info()
    return VersionResponse(
        version=settings.version,
        api_version=API_VERSION,
        environment=settings.environment,
        git_sha=release.git_sha,
        build_timestamp=release.build_timestamp,
        schema_version=release.schema_version,
        migration_version=release.migration_version,
    )
