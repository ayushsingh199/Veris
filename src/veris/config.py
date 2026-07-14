"""Centralized application configuration sourced from environment variables."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from veris.profiles import ProfileName

_LOGGER = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings sourced from environment variables and `.env`.

    All variables are read with the `VERIS_` prefix (e.g. `VERIS_LOG_LEVEL`).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VERIS_",
        case_sensitive=False,
        extra="ignore",
    )

    environment: ProfileName = Field(
        default="development",
        description=(
            "Runtime profile name: 'development', 'testing', 'staging', "
            "'production', or 'demo'. See `veris.profiles` for each profile's "
            "advisory defaults."
        ),
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Root logging level for the application.",
    )
    log_format: Literal["json", "console"] = Field(
        default="console",
        description="Log output format: structured JSON or human-readable console.",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached, process-wide `Settings` instance.

    Returns:
        The application settings instance, constructed once and reused for
        the lifetime of the process.

    Raises:
        pydantic.ValidationError: If an environment variable fails validation
            (e.g. an unrecognized `VERIS_LOG_LEVEL`).
    """
    try:
        return Settings()
    except Exception:
        _LOGGER.exception("Failed to load application settings from environment")
        raise
