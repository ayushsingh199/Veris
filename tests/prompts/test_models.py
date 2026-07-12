"""Tests for PromptConfig and FewShotExample validation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from veris.prompts.models import FewShotExample, PromptConfig


def test_valid_config_parses(valid_prompt_data: dict[str, Any]) -> None:
    """A well-formed mapping parses into a fully populated PromptConfig."""
    config = PromptConfig.model_validate(valid_prompt_data)

    assert config.version == "v1"
    assert config.model_name == "gpt-4o-mini"
    assert config.few_shot_examples == [FewShotExample(input="hi", output="hello")]


def test_few_shot_examples_default_to_empty_list(valid_prompt_data: dict[str, Any]) -> None:
    """Omitting few_shot_examples yields an empty list rather than an error."""
    del valid_prompt_data["few_shot_examples"]

    config = PromptConfig.model_validate(valid_prompt_data)

    assert config.few_shot_examples == []


@pytest.mark.parametrize(
    "missing_field",
    [
        "version",
        "created_at",
        "description",
        "model_name",
        "temperature",
        "max_tokens",
        "system_prompt",
    ],
)
def test_missing_required_field_raises(
    valid_prompt_data: dict[str, Any], missing_field: str
) -> None:
    """Every required field is enforced by validation."""
    del valid_prompt_data[missing_field]

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


@pytest.mark.parametrize("version", ["1", "version1", "v", "v1.0", "V1", ""])
def test_invalid_version_format_rejected(valid_prompt_data: dict[str, Any], version: str) -> None:
    """Version identifiers must match the 'vN' convention."""
    valid_prompt_data["version"] = version

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


def test_blank_system_prompt_rejected(valid_prompt_data: dict[str, Any]) -> None:
    """A whitespace-only system prompt is rejected as an empty prompt."""
    valid_prompt_data["system_prompt"] = "   "

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


def test_blank_description_rejected(valid_prompt_data: dict[str, Any]) -> None:
    """A blank description is rejected."""
    valid_prompt_data["description"] = ""

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


@pytest.mark.parametrize("temperature", [-0.1, 2.1, 5.0])
def test_temperature_out_of_range_rejected(
    valid_prompt_data: dict[str, Any], temperature: float
) -> None:
    """Temperature outside [0.0, 2.0] is rejected."""
    valid_prompt_data["temperature"] = temperature

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


@pytest.mark.parametrize("temperature", [0.0, 1.0, 2.0])
def test_temperature_boundary_values_accepted(
    valid_prompt_data: dict[str, Any], temperature: float
) -> None:
    """Temperature exactly at the documented boundaries is accepted."""
    valid_prompt_data["temperature"] = temperature

    config = PromptConfig.model_validate(valid_prompt_data)

    assert config.temperature == temperature


@pytest.mark.parametrize("max_tokens", [0, -1, 200_000])
def test_max_tokens_out_of_range_rejected(
    valid_prompt_data: dict[str, Any], max_tokens: int
) -> None:
    """max_tokens must be a positive integer within the supported ceiling."""
    valid_prompt_data["max_tokens"] = max_tokens

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


def test_naive_timestamp_rejected(valid_prompt_data: dict[str, Any]) -> None:
    """A timestamp without a UTC offset is rejected as invalid."""
    valid_prompt_data["created_at"] = datetime(2026, 1, 1)  # intentionally naive

    with pytest.raises(ValidationError):
        PromptConfig.model_validate(valid_prompt_data)


def test_aware_timestamp_accepted(valid_prompt_data: dict[str, Any]) -> None:
    """A timezone-aware timestamp is accepted."""
    valid_prompt_data["created_at"] = datetime(2026, 1, 1, tzinfo=UTC)

    config = PromptConfig.model_validate(valid_prompt_data)

    assert config.created_at.tzinfo is not None


def test_few_shot_example_blank_input_rejected() -> None:
    """A blank few-shot input is rejected."""
    with pytest.raises(ValidationError):
        FewShotExample(input="  ", output="ok")


def test_few_shot_example_blank_output_rejected() -> None:
    """A blank few-shot output is rejected."""
    with pytest.raises(ValidationError):
        FewShotExample(input="ok", output="")


def test_prompt_config_is_immutable(valid_prompt_data: dict[str, Any]) -> None:
    """PromptConfig instances cannot be mutated after construction."""
    config = PromptConfig.model_validate(valid_prompt_data)

    with pytest.raises(ValidationError):
        config.version = "v2"  # type: ignore[misc]
