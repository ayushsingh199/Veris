"""Cache backend configuration, sourced from the environment."""

from __future__ import annotations

import logging
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_LOGGER = logging.getLogger(__name__)


class CacheSettings(BaseSettings):
    """Settings for the `Cache` abstraction.

    All variables use the `VERIS_CACHE_` prefix (e.g. `VERIS_CACHE_BACKEND`).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VERIS_CACHE_",
        case_sensitive=False,
        extra="ignore",
    )

    backend: Literal["memory", "redis"] | None = Field(
        default=None,
        description=(
            "Explicit backend override. Defaults to the active runtime "
            "profile's suggested backend (see `veris.profiles`)."
        ),
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0", description="Redis connection URL for RedisCache."
    )
    default_ttl_seconds: float | None = Field(
        default=None, description="Default entry TTL when a caller doesn't specify one."
    )
