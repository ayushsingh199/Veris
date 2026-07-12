"""Exponential backoff retry policy for transient LLM provider failures."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import TypeVar

from veris.llm.exceptions import RetryLimitExceeded

_LOGGER = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass(frozen=True)
class RetryPolicy:
    """Retries a retryable async operation with exponential backoff.

    Only exceptions in `retryable_exceptions` trigger a retry; any other
    exception propagates immediately on the first attempt, so validation
    failures (e.g. `InvalidLLMResponse`) are never retried.
    """

    max_retries: int
    base_delay_seconds: float
    retryable_exceptions: tuple[type[Exception], ...]

    async def run(self, operation: Callable[[], Awaitable[T]]) -> T:
        """Execute `operation`, retrying on retryable failures with backoff.

        Args:
            operation: A zero-argument async callable to execute.

        Returns:
            The result of `operation` on success.

        Raises:
            RetryLimitExceeded: If a retryable exception persists past
                `max_retries` attempts.
        """
        attempt = 0
        while True:
            try:
                return await operation()
            except self.retryable_exceptions as exc:
                attempt += 1
                if attempt > self.max_retries:
                    _LOGGER.error("Retry limit exceeded after %d attempt(s): %s", attempt, exc)
                    raise RetryLimitExceeded(f"Exceeded {self.max_retries} retries: {exc}") from exc
                delay = self.base_delay_seconds * (2 ** (attempt - 1))
                _LOGGER.warning(
                    "Retryable failure on attempt %d/%d, retrying in %.2fs: %s",
                    attempt,
                    self.max_retries,
                    delay,
                    exc,
                )
                await asyncio.sleep(delay)
