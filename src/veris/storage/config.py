"""Storage backend configuration, sourced from the environment.

`resolve_database_url()` is the single source of truth for where Veris'
database lives when nothing more specific was configured — every other
default (`StorageSettings.database_url` below, `Database.__init__`'s own
fallback) calls this function rather than hardcoding a path, so there is
exactly one place that decides this.
"""

from __future__ import annotations

import logging
import os
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_LOGGER = logging.getLogger(__name__)

_LOCAL_DEFAULT_DATABASE_URL = "sqlite:///./veris.db"
_CLOUD_FALLBACK_DATABASE_URL = "sqlite:////tmp/veris.db"

# Platform-injected env vars that unconditionally exist on every Render or
# Railway service, regardless of how it was created (Blueprint, dashboard,
# CLI, ...) — detection never depends on the operator having configured
# anything correctly.
_RENDER_ENV_VARS = ("RENDER", "RENDER_SERVICE_ID")
_RAILWAY_ENV_VARS = ("RAILWAY_ENVIRONMENT", "RAILWAY_PROJECT_ID")

CloudProvider = Literal["render", "railway"]


def detect_cloud_provider() -> CloudProvider | None:
    """Detect which supported cloud platform this process is running on, if any.

    Returns:
        `"render"`, `"railway"`, or `None` for a local/unrecognized environment.
    """
    if any(os.environ.get(var) for var in _RENDER_ENV_VARS):
        return "render"
    if any(os.environ.get(var) for var in _RAILWAY_ENV_VARS):
        return "railway"
    return None


def resolve_database_url() -> str:
    """Resolve the default database URL, respecting the platform and its conventions.

    `VERIS_STORAGE_DATABASE_URL` itself is never read here — as a
    `default_factory` (below), pydantic-settings already gives that field
    priority over this function automatically, so an explicit
    `VERIS_STORAGE_DATABASE_URL` always wins regardless of what this
    function would otherwise return.

    Priority, once `VERIS_STORAGE_DATABASE_URL` is confirmed unset:

    1. The platform-standard `DATABASE_URL` environment variable — how
       Render, Railway, Heroku, and similar platforms inject a managed
       database add-on's connection string. Used verbatim.
    2. Render detected (`RENDER` or `RENDER_SERVICE_ID` set) -> a SQLite
       file under the system temp directory. Render's default filesystem
       is ephemeral and a persistent Disk's ownership can't be assumed;
       `/tmp` is reliably writable regardless of either.
    3. Railway detected (`RAILWAY_ENVIRONMENT` or `RAILWAY_PROJECT_ID`
       set) -> the same temp-directory SQLite file, for the same reason.
    4. Otherwise (local development, a plain `docker run`) ->
       `sqlite:///./veris.db`, the long-standing local default.

    Returns:
        A SQLAlchemy database URL.
    """
    database_url_env = os.environ.get("DATABASE_URL")
    if database_url_env:
        _LOGGER.info("Resolved database URL from DATABASE_URL environment variable")
        return database_url_env

    provider = detect_cloud_provider()
    if provider is not None:
        _LOGGER.info(
            "Detected cloud environment: provider=%s; no DATABASE_URL or "
            "VERIS_STORAGE_DATABASE_URL set, defaulting to %s. Set "
            "VERIS_STORAGE_DATABASE_URL to a persistent path if data must "
            "survive a restart.",
            provider,
            _CLOUD_FALLBACK_DATABASE_URL,
        )
        return _CLOUD_FALLBACK_DATABASE_URL

    _LOGGER.debug("No cloud environment detected; using the local default database URL")
    return _LOCAL_DEFAULT_DATABASE_URL


class StorageSettings(BaseSettings):
    """Settings for the persistent `RunStore` backend.

    All variables use the `VERIS_STORAGE_` prefix (e.g. `VERIS_STORAGE_DATABASE_URL`).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VERIS_STORAGE_",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    database_url: str = Field(
        default_factory=resolve_database_url,
        description=(
            "SQLAlchemy database URL. Defaults to resolve_database_url(): the "
            "platform DATABASE_URL if set, a temp-directory SQLite file on a "
            "detected Render/Railway deployment, or a local ./veris.db file "
            "otherwise."
        ),
    )

    @field_validator("database_url")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank database_url.

        Args:
            value: The raw `database_url` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("database_url must not be blank")
        return value
