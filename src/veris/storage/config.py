"""Storage backend configuration, sourced from the environment."""

from __future__ import annotations

import logging

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_LOGGER = logging.getLogger(__name__)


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
    )

    database_url: str = Field(
        default="sqlite:///./veris.db",
        description="SQLAlchemy database URL. Defaults to a local SQLite file.",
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
