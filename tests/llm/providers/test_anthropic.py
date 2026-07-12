"""Tests for the AnthropicProvider scaffold.

`complete()` is intentionally unimplemented; these tests verify the
scaffold is otherwise a complete, constructible LLMClient.
"""

from __future__ import annotations

import pytest

from veris.llm.base import CompletionRequest, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.models import ClassificationSchema
from veris.llm.providers.anthropic import AnthropicProvider


def test_anthropic_provider_is_an_llm_client() -> None:
    """AnthropicProvider satisfies the LLMClient interface."""
    provider = AnthropicProvider.from_settings(LLMSettings(_env_file=None))

    assert isinstance(provider, LLMClient)


def test_from_settings_carries_configured_model() -> None:
    """from_settings stores the configured model name for future use."""
    provider = AnthropicProvider.from_settings(
        LLMSettings(_env_file=None, model_name="claude-3-5-sonnet")
    )

    assert provider._model == "claude-3-5-sonnet"


async def test_complete_raises_not_implemented_error() -> None:
    """complete() raises a documented NotImplementedError, not a silent no-op."""
    provider = AnthropicProvider.from_settings(LLMSettings(_env_file=None))
    request = CompletionRequest(
        system_prompt="x",
        user_prompt="y",
        model="claude-3-5-sonnet",
        temperature=0.2,
        max_tokens=64,
        response_schema=ClassificationSchema,
    )

    with pytest.raises(NotImplementedError, match="not implemented"):
        await provider.complete(request)
