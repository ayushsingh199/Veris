"""Tests for MockProvider: determinism, schema coverage, and error handling."""

from __future__ import annotations

from typing import Literal

import pytest
from pydantic import BaseModel, Field

from veris.llm.base import CompletionRequest
from veris.llm.config import LLMSettings
from veris.llm.exceptions import InvalidLLMResponse
from veris.llm.models import ClassificationSchema
from veris.llm.providers.mock import MockProvider


def _make_request(user_prompt: str = "Email: my card was billed twice") -> CompletionRequest:
    return CompletionRequest(
        system_prompt="You classify emails.",
        user_prompt=user_prompt,
        model="mock-model",
        temperature=0.2,
        max_tokens=64,
        response_schema=ClassificationSchema,
    )


async def test_complete_returns_valid_classification_schema() -> None:
    """The mock provider returns a schema-valid ClassificationSchema instance."""
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    response = await provider.complete(_make_request())

    assert isinstance(response.parsed, ClassificationSchema)
    assert response.parsed.category in ("billing", "technical", "account", "general")
    assert response.parsed.summary.strip() != ""


async def test_complete_is_deterministic_for_same_request() -> None:
    """Identical requests produce identical parsed output."""
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))
    request = _make_request()

    first = await provider.complete(request)
    second = await provider.complete(request)

    assert first.parsed == second.parsed


async def test_complete_differs_for_different_user_prompts() -> None:
    """Different user prompts are very likely to produce different output."""
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    a = await provider.complete(_make_request("Email: my card was billed twice"))
    b = await provider.complete(_make_request("Email: the app crashes on startup"))

    assert a.parsed != b.parsed


async def test_complete_reports_positive_token_usage_and_latency() -> None:
    """Synthetic token counts and latency are positive."""
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    response = await provider.complete(_make_request())

    assert response.input_tokens > 0
    assert response.output_tokens > 0
    assert response.total_tokens == response.input_tokens + response.output_tokens
    assert response.latency_ms >= 0


async def test_complete_supports_int_float_bool_fields() -> None:
    """The generic value generator covers int, float, and bool field types."""

    class _RichSchema(BaseModel):
        score: int
        confidence: float
        flagged: bool

    request = CompletionRequest(
        system_prompt="x",
        user_prompt="y",
        model="mock-model",
        temperature=0.2,
        max_tokens=64,
        response_schema=_RichSchema,
    )
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    response = await provider.complete(request)

    assert isinstance(response.parsed, _RichSchema)
    assert isinstance(response.parsed.score, int)
    assert isinstance(response.parsed.confidence, float)
    assert isinstance(response.parsed.flagged, bool)


async def test_complete_raises_invalid_response_for_unsatisfiable_constraint() -> None:
    """A schema-level constraint the generator can't satisfy raises InvalidLLMResponse."""

    class _ConstrainedSchema(BaseModel):
        code: str = Field(min_length=100)

    request = CompletionRequest(
        system_prompt="x",
        user_prompt="y",
        model="mock-model",
        temperature=0.2,
        max_tokens=64,
        response_schema=_ConstrainedSchema,
    )
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    with pytest.raises(InvalidLLMResponse):
        await provider.complete(request)


async def test_complete_raises_invalid_response_for_unsupported_field_type() -> None:
    """A field type the generator cannot handle raises InvalidLLMResponse."""

    class _UnsupportedSchema(BaseModel):
        payload: list[str]

    request = CompletionRequest(
        system_prompt="x",
        user_prompt="y",
        model="mock-model",
        temperature=0.2,
        max_tokens=64,
        response_schema=_UnsupportedSchema,
    )
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    with pytest.raises(InvalidLLMResponse):
        await provider.complete(request)


async def test_complete_supports_literal_of_more_than_two_options() -> None:
    """Literal fields with several options are handled, not just the Category type."""

    class _PrioritySchema(BaseModel):
        priority: Literal["low", "medium", "high", "urgent"]

    request = CompletionRequest(
        system_prompt="x",
        user_prompt="y",
        model="mock-model",
        temperature=0.2,
        max_tokens=64,
        response_schema=_PrioritySchema,
    )
    provider = MockProvider.from_settings(LLMSettings(_env_file=None))

    response = await provider.complete(request)

    assert isinstance(response.parsed, _PrioritySchema)
    assert response.parsed.priority in ("low", "medium", "high", "urgent")
