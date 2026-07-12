"""Tests for LLMSettings validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.llm.config import LLMSettings, get_llm_settings


def test_defaults_are_valid() -> None:
    """The default LLMSettings values pass validation."""
    settings = LLMSettings(_env_file=None)

    assert settings.model_name == "gpt-4o-mini"
    assert settings.prompt_version is None
    assert settings.provider == "mock"


@pytest.mark.parametrize("provider", ["", "   "])
def test_rejects_blank_provider(provider: str) -> None:
    """A blank provider name is rejected."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, provider=provider)


@pytest.mark.parametrize("temperature", [-0.1, 2.1])
def test_rejects_temperature_out_of_range(temperature: float) -> None:
    """Temperature outside [0.0, 2.0] is rejected."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, temperature=temperature)


@pytest.mark.parametrize("max_tokens", [0, -10])
def test_rejects_non_positive_max_tokens(max_tokens: int) -> None:
    """max_tokens must be positive."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, max_tokens=max_tokens)


def test_rejects_non_positive_timeout() -> None:
    """timeout_seconds must be positive."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, timeout_seconds=0)


def test_rejects_non_positive_base_backoff() -> None:
    """base_backoff_seconds must be positive."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, base_backoff_seconds=0)


def test_rejects_negative_max_retries() -> None:
    """max_retries must not be negative."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, max_retries=-1)


def test_rejects_negative_input_pricing() -> None:
    """pricing_input_per_1k must not be negative."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, pricing_input_per_1k=-0.01)


def test_rejects_negative_output_pricing() -> None:
    """pricing_output_per_1k must not be negative."""
    with pytest.raises(ValidationError):
        LLMSettings(_env_file=None, pricing_output_per_1k=-0.01)


def test_prompt_version_can_be_pinned(monkeypatch: pytest.MonkeyPatch) -> None:
    """VERIS_LLM_PROMPT_VERSION pins a specific prompt version."""
    monkeypatch.setenv("VERIS_LLM_PROMPT_VERSION", "v1")

    settings = LLMSettings(_env_file=None)

    assert settings.prompt_version == "v1"


def test_get_llm_settings_is_cached() -> None:
    """get_llm_settings returns the same cached instance across calls."""
    assert get_llm_settings() is get_llm_settings()
