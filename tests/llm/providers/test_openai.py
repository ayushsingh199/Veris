"""Tests for OpenAIProvider: success, retries, timeouts, and bad responses.

The OpenAI SDK is always mocked here — no real API calls are made.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest
from openai import AsyncOpenAI

from tests.llm.conftest import (
    make_bad_request_error,
    make_connection_error,
    make_internal_server_error,
    make_rate_limit_error,
    make_timeout_error,
)
from veris.llm.base import CompletionRequest
from veris.llm.exceptions import InvalidLLMResponse, LLMTimeoutError, ProviderError
from veris.llm.models import ClassificationSchema
from veris.llm.providers.openai import OpenAIProvider


def _make_raw_completion(
    parsed: Any, prompt_tokens: int = 10, completion_tokens: int = 5
) -> SimpleNamespace:
    message = SimpleNamespace(parsed=parsed)
    choice = SimpleNamespace(message=message)
    usage = SimpleNamespace(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
    )
    return SimpleNamespace(choices=[choice], usage=usage)


def _make_request() -> CompletionRequest:
    return CompletionRequest(
        system_prompt="You classify emails.",
        user_prompt="Email: hello",
        model="gpt-4o-mini",
        temperature=0.2,
        max_tokens=64,
        response_schema=ClassificationSchema,
    )


def _make_sdk_client(parse_mock: AsyncMock) -> AsyncOpenAI:
    sdk_client = MagicMock()
    sdk_client.chat.completions.parse = parse_mock
    return cast(AsyncOpenAI, sdk_client)


def _make_client(parse_mock: AsyncMock, *, max_retries: int = 2) -> OpenAIProvider:
    return OpenAIProvider(
        sdk_client=_make_sdk_client(parse_mock),
        timeout_seconds=5.0,
        max_retries=max_retries,
        base_backoff_seconds=0.001,
    )


async def test_complete_returns_response_on_success() -> None:
    """A successful call returns parsed content and real token usage."""
    parsed = ClassificationSchema(category="billing", summary="A billing issue.")
    parse_mock = AsyncMock(
        return_value=_make_raw_completion(parsed, prompt_tokens=100, completion_tokens=20)
    )
    client = _make_client(parse_mock)

    response = await client.complete(_make_request())

    assert response.parsed is parsed
    assert response.input_tokens == 100
    assert response.output_tokens == 20
    assert response.total_tokens == 120
    assert response.latency_ms >= 0
    parse_mock.assert_awaited_once()


async def test_complete_measures_positive_latency() -> None:
    """Latency is measured and is a non-negative float."""
    parsed = ClassificationSchema(category="general", summary="General inquiry.")
    parse_mock = AsyncMock(return_value=_make_raw_completion(parsed))
    client = _make_client(parse_mock)

    response = await client.complete(_make_request())

    assert isinstance(response.latency_ms, float)
    assert response.latency_ms >= 0


async def test_complete_retries_transient_failure_then_succeeds() -> None:
    """A single connection error is retried and the eventual success is returned."""
    parsed = ClassificationSchema(category="technical", summary="A technical issue.")
    parse_mock = AsyncMock(
        side_effect=[make_connection_error(), _make_raw_completion(parsed)],
    )
    client = _make_client(parse_mock)

    response = await client.complete(_make_request())

    assert response.parsed is parsed
    assert parse_mock.await_count == 2


async def test_complete_raises_timeout_error_after_exhausting_retries() -> None:
    """Persistent timeouts surface as LLMTimeoutError, not a raw SDK exception."""
    parse_mock = AsyncMock(side_effect=make_timeout_error())
    client = _make_client(parse_mock, max_retries=1)

    with pytest.raises(LLMTimeoutError):
        await client.complete(_make_request())

    assert parse_mock.await_count == 2  # initial attempt + 1 retry


async def test_complete_raises_provider_error_after_exhausting_retries_on_rate_limit() -> None:
    """Persistent 429s surface as ProviderError after exhausting retries."""
    parse_mock = AsyncMock(side_effect=make_rate_limit_error())
    client = _make_client(parse_mock, max_retries=1)

    with pytest.raises(ProviderError):
        await client.complete(_make_request())

    assert parse_mock.await_count == 2


async def test_complete_raises_provider_error_after_exhausting_retries_on_server_error() -> None:
    """Persistent 5xx errors surface as ProviderError after exhausting retries."""
    parse_mock = AsyncMock(side_effect=make_internal_server_error())
    client = _make_client(parse_mock, max_retries=0)

    with pytest.raises(ProviderError):
        await client.complete(_make_request())

    assert parse_mock.await_count == 1


async def test_complete_raises_provider_error_immediately_for_bad_request() -> None:
    """A non-retryable SDK error (bad request) fails immediately without retrying."""
    parse_mock = AsyncMock(side_effect=make_bad_request_error())
    client = _make_client(parse_mock, max_retries=3)

    with pytest.raises(ProviderError):
        await client.complete(_make_request())

    assert parse_mock.await_count == 1


async def test_complete_raises_invalid_response_when_parsed_is_none() -> None:
    """A response with no parsed content raises InvalidLLMResponse, not retried."""
    parse_mock = AsyncMock(return_value=_make_raw_completion(None))
    client = _make_client(parse_mock, max_retries=3)

    with pytest.raises(InvalidLLMResponse):
        await client.complete(_make_request())

    assert parse_mock.await_count == 1


async def test_complete_raises_invalid_response_when_usage_is_missing() -> None:
    """A response with no usage information raises InvalidLLMResponse."""
    parsed = ClassificationSchema(category="billing", summary="A billing issue.")
    completion = _make_raw_completion(parsed)
    completion.usage = None
    parse_mock = AsyncMock(return_value=completion)
    client = _make_client(parse_mock, max_retries=3)

    with pytest.raises(InvalidLLMResponse):
        await client.complete(_make_request())


async def test_complete_raises_invalid_response_when_no_choices() -> None:
    """A response with an empty choices list raises InvalidLLMResponse."""
    completion = SimpleNamespace(choices=[], usage=SimpleNamespace())
    parse_mock = AsyncMock(return_value=completion)
    client = _make_client(parse_mock, max_retries=3)

    with pytest.raises(InvalidLLMResponse):
        await client.complete(_make_request())


async def test_complete_passes_request_parameters_to_sdk() -> None:
    """Model, temperature, max_tokens, and response schema are forwarded to the SDK."""
    parsed = ClassificationSchema(category="account", summary="Account access issue.")
    parse_mock = AsyncMock(return_value=_make_raw_completion(parsed))
    client = _make_client(parse_mock)
    request = _make_request()

    await client.complete(request)

    _, kwargs = parse_mock.call_args
    assert kwargs["model"] == request.model
    assert kwargs["temperature"] == request.temperature
    assert kwargs["max_tokens"] == request.max_tokens
    assert kwargs["response_format"] is request.response_schema
    assert kwargs["messages"][0] == {"role": "system", "content": request.system_prompt}
    assert kwargs["messages"][1] == {"role": "user", "content": request.user_prompt}
