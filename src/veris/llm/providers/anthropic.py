"""Scaffold for a future Anthropic-backed `LLMClient` implementation.

`AnthropicProvider` is a complete, registered, type-checked implementation
of the `LLMClient` interface — it proves the provider architecture is not
OpenAI-specific. Only `complete()` is unimplemented; everything else
(construction from settings, registration) works today.
"""

from __future__ import annotations

import logging

from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.registry import register_provider

_LOGGER = logging.getLogger(__name__)


class AnthropicProvider(LLMClient):
    """Scaffold for a future Anthropic (Claude) `LLMClient` implementation.

    Registered under the `'anthropic'` provider name so `LLMFactory` and
    the provider registry are already fully wired; only `complete()` needs
    a real API integration to become usable.
    """

    def __init__(
        self,
        *,
        model: str,
        timeout_seconds: float,
        max_retries: int,
        base_backoff_seconds: float,
    ) -> None:
        """Store configuration for a future Anthropic SDK client.

        Args:
            model: The Anthropic model identifier to use once implemented.
            timeout_seconds: Per-request timeout to apply once implemented.
            max_retries: Retry budget to apply once implemented.
            base_backoff_seconds: Backoff base to apply once implemented.
        """
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._base_backoff_seconds = base_backoff_seconds

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> AnthropicProvider:
        """Construct an `AnthropicProvider` from LLM settings.

        Args:
            settings: LLM configuration (model, timeout, retries, backoff).

        Returns:
            A new, not-yet-functional `AnthropicProvider` instance.
        """
        return cls(
            model=settings.model_name,
            timeout_seconds=settings.timeout_seconds,
            max_retries=settings.max_retries,
            base_backoff_seconds=settings.base_backoff_seconds,
        )

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Not yet implemented.

        Args:
            request: The prompts, model parameters, and response schema.

        Raises:
            NotImplementedError: Always. A real implementation needs to:
                (1) add the `anthropic` package as a project dependency;
                (2) construct an `anthropic.AsyncAnthropic` client in
                `from_settings()`, mirroring `OpenAIProvider.from_settings()`;
                (3) translate `CompletionRequest` into a Messages API call,
                using Anthropic's tool-use mechanism to force
                `request.response_schema`-shaped structured output (Anthropic
                has no direct `response_format` equivalent to OpenAI's);
                (4) map `anthropic.APITimeoutError`, `anthropic.RateLimitError`,
                `anthropic.APIConnectionError`, and 5xx `anthropic.APIStatusError`
                onto the same `RetryPolicy` used by `OpenAIProvider`, and
                everything else onto `ProviderError`;
                (5) read token usage from the response and return a
                `CompletionResponse`, exactly as `OpenAIProvider._to_completion_response`
                does today.
        """
        _LOGGER.error(
            "AnthropicProvider.complete() called but not implemented: model=%s", self._model
        )
        raise NotImplementedError(
            "AnthropicProvider.complete() is not implemented yet. "
            "See the method docstring for the integration plan; use "
            "provider='openai' or provider='mock' until this lands."
        )


register_provider("anthropic", AnthropicProvider)
