"""Tests for LLMFactory."""

from __future__ import annotations

import pytest

from veris.llm.config import LLMSettings
from veris.llm.exceptions import ProviderNotRegisteredError
from veris.llm.factory import LLMFactory
from veris.llm.providers.anthropic import AnthropicProvider
from veris.llm.providers.mock import MockProvider


def test_create_builds_mock_provider_by_default() -> None:
    """With provider='mock' (the LLMSettings default), create() returns a MockProvider."""
    factory = LLMFactory(LLMSettings(_env_file=None))

    client = factory.create()

    assert isinstance(client, MockProvider)


def test_create_respects_explicit_provider_name_override() -> None:
    """An explicit provider_name argument overrides the configured default."""
    factory = LLMFactory(LLMSettings(_env_file=None, provider="mock"))

    client = factory.create("anthropic")

    assert isinstance(client, AnthropicProvider)


def test_create_raises_for_unregistered_provider() -> None:
    """An unknown provider name raises ProviderNotRegisteredError."""
    factory = LLMFactory(LLMSettings(_env_file=None))

    with pytest.raises(ProviderNotRegisteredError):
        factory.create("not-a-real-provider")


def test_factory_uses_default_settings_when_none_given(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without settings, the factory falls back to the cached global LLMSettings."""
    from veris.llm import config as llm_config

    llm_config.get_llm_settings.cache_clear()
    monkeypatch.setenv("VERIS_LLM_PROVIDER", "mock")

    factory = LLMFactory()
    client = factory.create()

    assert isinstance(client, MockProvider)
    llm_config.get_llm_settings.cache_clear()
