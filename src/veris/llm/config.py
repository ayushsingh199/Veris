"""Environment-driven configuration for the LLM abstraction layer."""

from __future__ import annotations

import logging
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_LOGGER = logging.getLogger(__name__)

_MIN_TEMPERATURE = 0.0
_MAX_TEMPERATURE = 2.0


class LLMSettings(BaseSettings):
    """Configuration for the LLM client and classifier.

    All variables are read with the `VERIS_LLM_` prefix (e.g.
    `VERIS_LLM_MODEL_NAME`). The OpenAI API key itself is intentionally not
    a field here: it is read by the `openai` SDK from the standard
    `OPENAI_API_KEY` environment variable.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="VERIS_LLM_",
        case_sensitive=False,
        extra="ignore",
    )

    provider: str = Field(
        default="mock",
        description=(
            "Registered LLM provider name (see veris.llm.registry), e.g. "
            "'openai', 'anthropic', or 'mock'. Defaults to 'mock' so local "
            "development and tests never require an API key or network access."
        ),
    )
    model_name: str = Field(default="gpt-4o-mini", description="Default OpenAI chat model.")
    temperature: float = Field(default=0.2, description="Default sampling temperature.")
    max_tokens: int = Field(default=512, description="Default max completion tokens.")
    timeout_seconds: float = Field(default=30.0, description="Per-request timeout in seconds.")
    max_retries: int = Field(default=3, description="Max retry attempts for retryable failures.")
    base_backoff_seconds: float = Field(
        default=1.0, description="Base delay for exponential backoff between retries."
    )
    prompt_version: str | None = Field(
        default=None, description="Pinned prompt version, e.g. 'v1'. None means 'use latest'."
    )
    pricing_input_per_1k: float = Field(
        default=0.00015, description="USD cost per 1,000 input tokens."
    )
    pricing_output_per_1k: float = Field(
        default=0.0006, description="USD cost per 1,000 output tokens."
    )

    @field_validator("provider")
    @classmethod
    def _validate_provider_not_blank(cls, value: str) -> str:
        """Ensure the provider name is not blank.

        Deliberately not restricted to a closed set of literals here: the
        provider registry (not this settings model) is the source of truth
        for which names are valid, so new providers never require a change
        to `LLMSettings`.

        Args:
            value: The raw `provider` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("provider must not be blank")
        return value

    @field_validator("temperature")
    @classmethod
    def _validate_temperature_range(cls, value: float) -> float:
        """Restrict temperature to the supported sampling range.

        Args:
            value: The raw `temperature` field value.

        Returns:
            The validated temperature.

        Raises:
            ValueError: If the value falls outside `[0.0, 2.0]`.
        """
        if not (_MIN_TEMPERATURE <= value <= _MAX_TEMPERATURE):
            raise ValueError(
                f"temperature must be between {_MIN_TEMPERATURE} and "
                f"{_MAX_TEMPERATURE}, got {value}"
            )
        return value

    @field_validator("max_tokens")
    @classmethod
    def _validate_max_tokens(cls, value: int) -> int:
        """Ensure max_tokens is positive.

        Args:
            value: The raw `max_tokens` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is not positive.
        """
        if value <= 0:
            raise ValueError(f"max_tokens must be positive, got {value}")
        return value

    @field_validator("timeout_seconds", "base_backoff_seconds")
    @classmethod
    def _validate_positive_seconds(cls, value: float) -> float:
        """Ensure a duration field is positive.

        Args:
            value: The raw duration field value, in seconds.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is not positive.
        """
        if value <= 0:
            raise ValueError(f"value must be positive, got {value}")
        return value

    @field_validator("max_retries")
    @classmethod
    def _validate_max_retries(cls, value: int) -> int:
        """Ensure max_retries is not negative.

        Args:
            value: The raw `max_retries` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError(f"max_retries must not be negative, got {value}")
        return value

    @field_validator("pricing_input_per_1k", "pricing_output_per_1k")
    @classmethod
    def _validate_pricing(cls, value: float) -> float:
        """Ensure a configured price is not negative.

        Args:
            value: The raw pricing field value, in USD per 1,000 tokens.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is negative.
        """
        if value < 0:
            raise ValueError(f"pricing values must not be negative, got {value}")
        return value


@lru_cache(maxsize=1)
def get_llm_settings() -> LLMSettings:
    """Return a cached, process-wide `LLMSettings` instance.

    Returns:
        The LLM settings instance, constructed once and reused for the
        lifetime of the process.

    Raises:
        pydantic.ValidationError: If an environment variable fails validation.
    """
    try:
        return LLMSettings()
    except Exception:
        _LOGGER.exception("Failed to load LLM settings from environment")
        raise
