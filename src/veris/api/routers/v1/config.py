"""Configuration resource endpoint."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_config_service
from veris.api.schemas.config import ConfigResponse
from veris.api.services.config_service import ConfigService

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/config", tags=["config"], dependencies=[Depends(require_authentication)]
)


@router.get("", response_model=ConfigResponse, summary="Get sanitized runtime configuration")
async def get_config(service: ConfigService = Depends(get_config_service)) -> ConfigResponse:
    """Return a sanitized snapshot of the running application's configuration.

    Args:
        service: Injected `ConfigService`.

    Returns:
        The `ConfigResponse`. Secrets are never included, only whether
        they're configured.
    """
    snapshot = service.get_config()
    return ConfigResponse(
        environment=snapshot.environment,
        log_level=snapshot.log_level,
        log_format=snapshot.log_format,
        llm_provider=snapshot.llm_provider,
        storage_backend_configured=snapshot.storage_backend_configured,
        notifications_enabled_channels=snapshot.notifications_enabled_channels,
        notifications_slack_configured=snapshot.notifications_slack_configured,
        notifications_webhook_configured=snapshot.notifications_webhook_configured,
        auth_mode=snapshot.auth_mode,
    )
