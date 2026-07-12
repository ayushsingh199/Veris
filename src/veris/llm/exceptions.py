"""Typed exceptions for the LLM abstraction layer.

Providers (e.g. `OpenAIProvider`) must catch provider SDK exceptions and
re-raise one of these instead, so no raw SDK exception ever crosses the
`LLMClient` boundary.

`PromptNotFoundError` is intentionally not redefined here: the classifier
reuses `veris.prompts.exceptions.PromptNotFoundError` rather than
duplicating an exception type that already exists for the same concept.
"""

from __future__ import annotations


class LLMError(Exception):
    """Base class for all LLM abstraction layer errors."""


class ProviderError(LLMError):
    """Raised when the underlying LLM provider returns a non-retryable failure."""


class LLMTimeoutError(ProviderError):
    """Raised when a request to the LLM provider times out.

    Named `LLMTimeoutError` rather than `TimeoutError` to avoid shadowing
    the built-in `TimeoutError`.
    """


class RetryLimitExceeded(LLMError):
    """Raised when a retryable failure persists past the configured retry limit."""


class InvalidLLMResponse(LLMError):
    """Raised when the LLM response cannot be parsed into the expected schema.

    Never retried: a malformed response for a given input is a deterministic
    failure, not a transient one.
    """


class ProviderNotRegisteredError(LLMError):
    """Raised when `LLMFactory` or the registry is asked for an unknown provider name."""
