"""Configuration resource schema."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class ConfigResponse(BaseModel):
    """A sanitized snapshot of the running application's configuration.

    Secrets (webhook URLs, API keys) are never included — only whether
    they are configured, so `GET /api/v1/config` is safe to expose to any
    authenticated caller.
    """

    model_config = ConfigDict(frozen=True)

    environment: str = Field(..., description="Deployment environment name.")
    log_level: str = Field(..., description="Root logging level.")
    log_format: str = Field(..., description="Log output format: console or json.")
    llm_provider: str = Field(..., description="Default registered LLM provider name.")
    storage_backend_configured: bool = Field(
        ..., description="Whether a persistent RunStore database URL is configured."
    )
    notifications_enabled_channels: list[str] = Field(
        ..., description="Notification channel names configured for dispatch."
    )
    notifications_slack_configured: bool = Field(
        ..., description="Whether a Slack webhook URL is configured."
    )
    notifications_webhook_configured: bool = Field(
        ..., description="Whether a generic webhook URL is configured."
    )
    auth_mode: str = Field(..., description="The active authentication mode: 'none' or 'api_key'.")
