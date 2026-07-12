"""Tests for the provider registry."""

from __future__ import annotations

import pytest

from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.exceptions import ProviderNotRegisteredError
from veris.llm.registry import get_provider_class, list_providers, register_provider


class _FakeProvider(LLMClient):
    """A minimal LLMClient subclass for registry tests."""

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> _FakeProvider:
        return cls()

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        raise NotImplementedError


def test_register_and_get_provider_round_trips() -> None:
    """A registered provider can be retrieved by name."""
    register_provider("fake-registry-test", _FakeProvider)

    assert get_provider_class("fake-registry-test") is _FakeProvider


def test_real_providers_are_registered_on_import() -> None:
    """Importing veris.llm.providers registers openai, anthropic, and mock."""
    import veris.llm.providers  # noqa: F401

    assert {"openai", "anthropic", "mock"}.issubset(set(list_providers()))


def test_get_provider_class_raises_for_unknown_name() -> None:
    """An unregistered provider name raises a descriptive error."""
    with pytest.raises(ProviderNotRegisteredError, match="definitely-not-a-real-provider"):
        get_provider_class("definitely-not-a-real-provider")


def test_register_provider_rejects_blank_name() -> None:
    """A blank provider name is rejected."""
    with pytest.raises(ValueError, match="blank"):
        register_provider("", _FakeProvider)


def test_register_provider_rejects_non_llmclient_subclass() -> None:
    """A class that does not subclass LLMClient is rejected."""

    class _NotAProvider:
        pass

    with pytest.raises(ValueError, match="LLMClient"):
        register_provider("not-a-provider", _NotAProvider)  # type: ignore[arg-type]


def test_list_providers_returns_sorted_names() -> None:
    """list_providers returns names in sorted order."""
    register_provider("zzz-fake", _FakeProvider)
    register_provider("aaa-fake", _FakeProvider)

    names = list_providers()

    assert names == sorted(names)
    assert "aaa-fake" in names
    assert "zzz-fake" in names


def test_register_provider_overwrite_logs_warning(caplog: pytest.LogCaptureFixture) -> None:
    """Re-registering a name under a different class logs a warning but succeeds."""

    class _OtherFakeProvider(LLMClient):
        @classmethod
        def from_settings(cls, settings: LLMSettings) -> _OtherFakeProvider:
            return cls()

        async def complete(self, request: CompletionRequest) -> CompletionResponse:
            raise NotImplementedError

    register_provider("overwrite-fake", _FakeProvider)
    with caplog.at_level("WARNING", logger="veris.llm.registry"):
        register_provider("overwrite-fake", _OtherFakeProvider)

    assert get_provider_class("overwrite-fake") is _OtherFakeProvider
    assert any("Overwriting" in record.message for record in caplog.records)
