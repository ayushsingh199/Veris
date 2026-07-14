"""API layer configuration, sourced from the environment.

Kept separate from `veris.config.Settings` (application-wide) and
`veris.storage.config.StorageSettings` — this is specifically what the
FastAPI layer needs to know: OpenAPI metadata, auth mode, CORS, and where
to find the persistent backend those other settings already describe.
"""

from __future__ import annotations

import logging
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_LOGGER = logging.getLogger(__name__)

API_VERSION = "v1"


class APISettings(BaseSettings):
    """Settings for the FastAPI service layer.

    All variables use the `VERIS_API_` prefix (e.g. `VERIS_API_AUTH_MODE`).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VERIS_API_",
        case_sensitive=False,
        extra="ignore",
    )

    title: str = Field(default="Veris API", description="OpenAPI document title.")
    description: str = Field(
        default="REST API for the Veris Model Regression Detection System.",
        description="OpenAPI document description.",
    )
    version: str = Field(default="1.0.0", description="API build version (OpenAPI 'info.version').")
    environment: str = Field(default="development", description="Deployment environment name.")

    database_url: str | None = Field(
        default=None,
        description="SQLAlchemy URL for the RunStore. Defaults to StorageSettings' own default.",
    )

    auth_mode: Literal["none", "api_key"] = Field(
        default="none", description="Authentication strategy: 'none' or 'api_key'."
    )
    api_keys: list[str] = Field(
        default_factory=list, description="Valid API keys, required when auth_mode='api_key'."
    )

    cors_allow_origins: list[str] = Field(
        default_factory=lambda: ["*"], description="Allowed CORS origins."
    )
    cors_allow_credentials: bool = Field(
        default=False, description="Whether CORS responses allow credentials."
    )

    gzip_minimum_size: int = Field(
        default=1000,
        description="Minimum response size, in bytes, before gzip compression applies.",
    )

    request_id_header: str = Field(
        default="X-Request-ID",
        description="The header name request ids are read from and written to.",
    )

    reports_output_dir: str = Field(
        default="reports", description="Directory ReportService writes generated HTML reports to."
    )

    @model_validator(mode="after")
    def _validate_api_key_mode(self) -> APISettings:
        """Ensure at least one API key is configured when `auth_mode='api_key'`.

        Returns:
            This instance, unmodified.

        Raises:
            ValueError: If `auth_mode='api_key'` but `api_keys` is empty.
        """
        if self.auth_mode == "api_key" and not self.api_keys:
            raise ValueError("api_keys must be configured when auth_mode='api_key'")
        return self


def get_api_settings() -> APISettings:
    """Build a fresh `APISettings` instance from the environment.

    Returns:
        The API settings instance.

    Raises:
        pydantic.ValidationError: If an environment variable fails validation.
    """
    try:
        return APISettings()
    except Exception:
        _LOGGER.exception("Failed to load API settings from environment")
        raise
