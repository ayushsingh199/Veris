"""Provider-agnostic LLM abstraction — the "port" in clean architecture.

`CompletionRequest` and `CompletionResponse` are internal transfer objects
between trusted code (never deserialized from untrusted external input), so
they are plain frozen dataclasses rather than Pydantic models.

Nothing in this module knows about email classification, few-shot prompts,
or any other application-specific concept — it is reusable for any future
task that needs a structured completion from an LLM.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import BaseModel

if TYPE_CHECKING:
    from veris.llm.config import LLMSettings


@dataclass(frozen=True)
class CompletionRequest:
    """A single request for a structured completion from an LLM."""

    system_prompt: str
    user_prompt: str
    model: str
    temperature: float
    max_tokens: int
    response_schema: type[BaseModel]


@dataclass(frozen=True)
class CompletionResponse:
    """The result of a structured completion, with usage and latency."""

    parsed: BaseModel
    input_tokens: int
    output_tokens: int
    total_tokens: int
    latency_ms: float


class LLMClient(ABC):
    """Abstract interface for structured LLM completions.

    Concrete providers (e.g. `OpenAIProvider`, `MockProvider`) implement
    this interface so that application-layer code (`CustomerSupportClassifier`,
    `LLMFactory`) depends only on the abstraction, never on a specific
    provider SDK or construction detail.
    """

    @classmethod
    @abstractmethod
    def from_settings(cls, settings: LLMSettings) -> LLMClient:
        """Construct this provider from LLM configuration.

        This is what lets `LLMFactory` build any registered provider
        generically, without knowing each provider's own construction
        requirements (SDK client setup, credentials, etc.).

        Args:
            settings: LLM configuration (model, timeouts, retries, pricing, ...).

        Returns:
            A ready-to-use instance of this provider.
        """

    @abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Request a structured completion from the LLM.

        Args:
            request: The system/user prompts, model parameters, and the
                Pydantic schema the response must conform to.

        Returns:
            A `CompletionResponse` containing the parsed, validated result
            and usage/latency telemetry.

        Raises:
            ProviderError: If the provider returns a non-retryable failure.
            LLMTimeoutError: If the request times out.
            RetryLimitExceeded: If retryable failures persist past the retry limit.
            InvalidLLMResponse: If the response cannot be parsed into `response_schema`.
        """
