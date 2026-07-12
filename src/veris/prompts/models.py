"""Domain models for versioned prompt configuration."""

from __future__ import annotations

from datetime import datetime
from re import fullmatch

from pydantic import BaseModel, ConfigDict, Field, field_validator

_VERSION_PATTERN = r"v[0-9]+"
_MIN_TEMPERATURE = 0.0
_MAX_TEMPERATURE = 2.0
_MAX_TOKENS_CEILING = 128_000


class FewShotExample(BaseModel):
    """A single input/output pair used to few-shot prime a prompt."""

    model_config = ConfigDict(frozen=True)

    input: str = Field(..., description="Example user input.")
    output: str = Field(..., description="Expected model output for the input.")

    @field_validator("input", "output")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject example text that is empty or only whitespace.

        Args:
            value: The raw field value supplied for `input` or `output`.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("few-shot example fields must not be blank")
        return value


class PromptConfig(BaseModel):
    """A single, immutable, versioned prompt configuration.

    Instances are typically produced by a `PromptRepository` implementation
    (e.g. by parsing a YAML file under `prompts/`) and are never mutated
    after construction.
    """

    model_config = ConfigDict(frozen=True)

    version: str = Field(..., description="Prompt version identifier, e.g. 'v1'.")
    created_at: datetime = Field(..., description="Timezone-aware creation timestamp.")
    description: str = Field(..., description="Human-readable summary of this revision.")
    model_name: str = Field(..., description="Target LLM model identifier.")
    temperature: float = Field(..., description="Sampling temperature.")
    max_tokens: int = Field(..., description="Maximum number of tokens to generate.")
    system_prompt: str = Field(..., description="The system prompt text.")
    few_shot_examples: list[FewShotExample] = Field(
        default_factory=list,
        description="Few-shot examples bundled with this prompt revision.",
    )

    @field_validator("version")
    @classmethod
    def _validate_version_format(cls, value: str) -> str:
        """Ensure the version identifier follows the `vN` convention.

        Args:
            value: The raw `version` field value.

        Returns:
            The validated version string.

        Raises:
            ValueError: If the value does not match `v` followed by digits.
        """
        if not fullmatch(_VERSION_PATTERN, value):
            raise ValueError(
                f"version must match pattern '{_VERSION_PATTERN}' (e.g. 'v1'), got {value!r}"
            )
        return value

    @field_validator("created_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the creation timestamp is timezone-aware.

        Args:
            value: The parsed `created_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("created_at must be timezone-aware (include a UTC offset)")
        return value

    @field_validator("description", "model_name", "system_prompt")
    @classmethod
    def _reject_blank_text(cls, value: str) -> str:
        """Reject required text fields that are empty or whitespace-only.

        Args:
            value: The raw field value.

        Returns:
            The validated, unmodified value.

        Raises:
            ValueError: If the value is empty or whitespace-only.
        """
        if not value.strip():
            raise ValueError("field must not be blank")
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
        """Restrict max_tokens to a positive, bounded range.

        Args:
            value: The raw `max_tokens` field value.

        Returns:
            The validated token count.

        Raises:
            ValueError: If the value is not a positive integer within bounds.
        """
        if not (0 < value <= _MAX_TOKENS_CEILING):
            raise ValueError(f"max_tokens must be between 1 and {_MAX_TOKENS_CEILING}, got {value}")
        return value
