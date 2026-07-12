"""Tests for RetryPolicy: backoff, retry limits, and non-retryable propagation."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from veris.llm.exceptions import RetryLimitExceeded
from veris.llm.retry import RetryPolicy


class _RetryableError(Exception):
    """A stand-in retryable exception for testing."""


class _OtherError(Exception):
    """A stand-in non-retryable exception for testing."""


async def test_run_returns_result_on_first_success() -> None:
    """A successful first attempt returns immediately without retrying."""
    policy = RetryPolicy(
        max_retries=3, base_delay_seconds=0.001, retryable_exceptions=(_RetryableError,)
    )
    operation = AsyncMock(return_value="ok")

    result = await policy.run(operation)

    assert result == "ok"
    assert operation.await_count == 1


async def test_run_retries_then_succeeds() -> None:
    """A retryable failure followed by success returns the successful result."""
    policy = RetryPolicy(
        max_retries=3, base_delay_seconds=0.001, retryable_exceptions=(_RetryableError,)
    )
    operation = AsyncMock(side_effect=[_RetryableError("transient"), "ok"])

    result = await policy.run(operation)

    assert result == "ok"
    assert operation.await_count == 2


async def test_run_raises_retry_limit_exceeded_after_max_retries() -> None:
    """Exhausting all retries raises RetryLimitExceeded."""
    policy = RetryPolicy(
        max_retries=2, base_delay_seconds=0.001, retryable_exceptions=(_RetryableError,)
    )
    operation = AsyncMock(side_effect=_RetryableError("persistent failure"))

    with pytest.raises(RetryLimitExceeded):
        await policy.run(operation)

    assert operation.await_count == 3  # initial attempt + 2 retries


async def test_run_does_not_retry_non_retryable_exception() -> None:
    """A non-retryable exception propagates immediately, unmodified."""
    policy = RetryPolicy(
        max_retries=3, base_delay_seconds=0.001, retryable_exceptions=(_RetryableError,)
    )
    operation = AsyncMock(side_effect=_OtherError("do not retry me"))

    with pytest.raises(_OtherError):
        await policy.run(operation)

    assert operation.await_count == 1


async def test_run_with_zero_retries_fails_on_first_error() -> None:
    """max_retries=0 means a single attempt: any failure exceeds the budget."""
    policy = RetryPolicy(
        max_retries=0, base_delay_seconds=0.001, retryable_exceptions=(_RetryableError,)
    )
    operation = AsyncMock(side_effect=_RetryableError("fails once"))

    with pytest.raises(RetryLimitExceeded):
        await policy.run(operation)

    assert operation.await_count == 1


async def test_retry_limit_exceeded_chains_the_original_exception() -> None:
    """The raised RetryLimitExceeded preserves the underlying cause."""
    policy = RetryPolicy(
        max_retries=0, base_delay_seconds=0.001, retryable_exceptions=(_RetryableError,)
    )
    original = _RetryableError("root cause")
    operation = AsyncMock(side_effect=original)

    with pytest.raises(RetryLimitExceeded) as exc_info:
        await policy.run(operation)

    assert exc_info.value.__cause__ is original
