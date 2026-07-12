"""OpenAI-backed implementation of the `LLMClient` port.

This is the only module in `veris.llm` that imports the `openai` SDK.
Raw SDK exceptions are translated to our typed exceptions at the boundary;
callers of `OpenAIProvider.complete()` never see an `openai.*` exception.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import openai
from openai import AsyncOpenAI

from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.exceptions import (
    InvalidLLMResponse,
    LLMTimeoutError,
    ProviderError,
    RetryLimitExceeded,
)
from veris.llm.registry import register_provider
from veris.llm.retry import RetryPolicy

_LOGGER = logging.getLogger(__name__)

# Timeouts, rate limits, connection blips, and 5xx responses are treated as
# transient and retried with backoff. Everything else (bad request, auth,
# not found, ...) fails immediately without retrying.
_RETRYABLE_EXCEPTIONS: tuple[type[Exception], ...] = (
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.RateLimitError,
    openai.InternalServerError,
)


class OpenAIProvider(LLMClient):
    """`LLMClient` implementation backed by the official OpenAI Python SDK."""

    def __init__(
        self,
        *,
        sdk_client: AsyncOpenAI,
        timeout_seconds: float,
        max_retries: int,
        base_backoff_seconds: float,
    ) -> None:
        """Initialize the provider.

        Args:
            sdk_client: A configured `AsyncOpenAI` instance (or a
                structurally-compatible test double exposing
                `chat.completions.parse`).
            timeout_seconds: Per-request timeout, in seconds, passed to the SDK.
            max_retries: Maximum retry attempts for retryable failures.
            base_backoff_seconds: Base delay for exponential backoff between retries.
        """
        self._sdk_client = sdk_client
        self._timeout_seconds = timeout_seconds
        self._retry_policy = RetryPolicy(
            max_retries=max_retries,
            base_delay_seconds=base_backoff_seconds,
            retryable_exceptions=_RETRYABLE_EXCEPTIONS,
        )

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> OpenAIProvider:
        """Construct an `OpenAIProvider` from LLM settings.

        Builds a default `AsyncOpenAI` SDK client, which reads its API key
        from the standard `OPENAI_API_KEY` environment variable.

        Args:
            settings: LLM configuration (timeout, retries, backoff).

        Returns:
            A ready-to-use `OpenAIProvider`.
        """
        sdk_client = AsyncOpenAI(timeout=settings.timeout_seconds)
        return cls(
            sdk_client=sdk_client,
            timeout_seconds=settings.timeout_seconds,
            max_retries=settings.max_retries,
            base_backoff_seconds=settings.base_backoff_seconds,
        )

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Request a structured completion from OpenAI.

        Args:
            request: The prompts, model parameters, and response schema.

        Returns:
            A `CompletionResponse` with the parsed result and usage/latency telemetry.

        Raises:
            LLMTimeoutError: If the request times out on every retry attempt.
            ProviderError: If OpenAI returns a non-retryable failure, or a
                retryable failure that persists for a non-timeout reason.
            RetryLimitExceeded: Never escapes this method directly; retries
                exhausted by a timeout or provider failure are re-raised as
                `LLMTimeoutError` or `ProviderError` respectively.
            InvalidLLMResponse: If OpenAI does not return a parsed result
                matching `request.response_schema`, or omits usage data.
        """
        _LOGGER.info("Requesting completion: model=%s", request.model)
        start = time.perf_counter()

        async def _call() -> Any:
            return await self._sdk_client.chat.completions.parse(
                model=request.model,
                messages=[
                    {"role": "system", "content": request.system_prompt},
                    {"role": "user", "content": request.user_prompt},
                ],
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                response_format=request.response_schema,
                timeout=self._timeout_seconds,
            )

        try:
            completion = await self._retry_policy.run(_call)
        except RetryLimitExceeded as exc:
            cause = exc.__cause__
            if isinstance(cause, openai.APITimeoutError):
                _LOGGER.error("Request timed out after exhausting retries: model=%s", request.model)
                raise LLMTimeoutError(
                    f"Request to {request.model} timed out after retries"
                ) from exc
            _LOGGER.error(
                "Provider request failed after exhausting retries: model=%s cause=%s",
                request.model,
                cause,
            )
            raise ProviderError(f"OpenAI request failed after retries: {cause}") from exc
        except openai.OpenAIError as exc:
            _LOGGER.error("Provider request failed: model=%s error=%s", request.model, exc)
            raise ProviderError(f"OpenAI request failed: {exc}") from exc

        latency_ms = (time.perf_counter() - start) * 1000
        return self._to_completion_response(completion, latency_ms)

    def _to_completion_response(self, completion: Any, latency_ms: float) -> CompletionResponse:
        """Validate and convert a raw SDK completion into a `CompletionResponse`.

        Args:
            completion: The raw `ParsedChatCompletion` returned by the SDK.
            latency_ms: Measured request latency, in milliseconds.

        Returns:
            The validated `CompletionResponse`.

        Raises:
            InvalidLLMResponse: If the completion has no choices, no parsed
                result, or no usage information.
        """
        if not completion.choices:
            _LOGGER.error("OpenAI response contained no choices")
            raise InvalidLLMResponse("OpenAI response contained no choices")

        parsed = completion.choices[0].message.parsed
        if parsed is None:
            _LOGGER.error("OpenAI response could not be parsed into the expected schema")
            raise InvalidLLMResponse("OpenAI response did not match the expected schema")

        usage = completion.usage
        if usage is None:
            _LOGGER.error("OpenAI response is missing usage information")
            raise InvalidLLMResponse("OpenAI response is missing token usage information")

        _LOGGER.info(
            "Completion succeeded: latency_ms=%.1f input_tokens=%d output_tokens=%d",
            latency_ms,
            usage.prompt_tokens,
            usage.completion_tokens,
        )
        return CompletionResponse(
            parsed=parsed,
            input_tokens=usage.prompt_tokens,
            output_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            latency_ms=latency_ms,
        )


register_provider("openai", OpenAIProvider)
