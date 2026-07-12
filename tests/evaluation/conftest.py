"""Shared fixtures and test doubles for evaluation engine tests.

`FakeTaskHandler` and its schema are deliberately unrelated to email
classification — using them (rather than the real
`EmailClassificationTaskHandler`) to test `EvaluationRunner` and
`PredictionExecutor` is itself evidence that the engine is task-agnostic.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel

from veris.evaluation.task_handler import TaskHandler
from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.prompts.models import PromptConfig


class FakeOutputSchema(BaseModel):
    """A minimal generic response schema, unrelated to email classification."""

    label: str


class FakeTaskHandler(TaskHandler):
    """A generic, in-memory `TaskHandler` used to test the engine without email classification."""

    def __init__(self, records: list[dict[str, Any]] | None = None) -> None:
        self.records = (
            records
            if records is not None
            else [
                {"id": "rec-1", "text": "hello", "label": "a"},
                {"id": "rec-2", "text": "world", "label": "b"},
                {"id": "rec-3", "text": "foo", "label": "a"},
            ]
        )

    def load_dataset(self, dataset_version: str | None) -> list[dict[str, Any]]:
        return self.records

    def record_id(self, record: dict[str, Any]) -> str:
        return str(record["id"])

    def expected_output(self, record: dict[str, Any]) -> dict[str, Any]:
        return {"label": record["label"]}

    def build_request(
        self, record: dict[str, Any], prompt: PromptConfig, model: str
    ) -> CompletionRequest:
        return CompletionRequest(
            system_prompt=prompt.system_prompt,
            user_prompt=record["text"],
            model=model,
            temperature=prompt.temperature,
            max_tokens=prompt.max_tokens,
            response_schema=FakeOutputSchema,
        )


def make_prompt(**overrides: Any) -> PromptConfig:
    """Build a minimal valid `PromptConfig` for tests.

    Args:
        **overrides: Field values to override in the base configuration.

    Returns:
        A valid `PromptConfig` instance.
    """
    data: dict[str, Any] = {
        "version": "v1",
        "created_at": datetime(2026, 1, 1, tzinfo=UTC),
        "description": "test prompt",
        "model_name": "test-model",
        "temperature": 0.2,
        "max_tokens": 64,
        "system_prompt": "You are a helpful test assistant.",
    }
    data.update(overrides)
    return PromptConfig(**data)


def make_response(
    label: str = "a",
    *,
    latency_ms: float = 10.0,
    input_tokens: int = 5,
    output_tokens: int = 3,
) -> CompletionResponse:
    """Build a `CompletionResponse` wrapping a `FakeOutputSchema`.

    Args:
        label: The value for the schema's `label` field.
        latency_ms: Synthetic latency to report.
        input_tokens: Synthetic input token count.
        output_tokens: Synthetic output token count.

    Returns:
        A `CompletionResponse` ready to return from a test double.
    """
    return CompletionResponse(
        parsed=FakeOutputSchema(label=label),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
        latency_ms=latency_ms,
    )


class ScriptedLLMClient(LLMClient):
    """An `LLMClient` whose `complete()` results are scripted, in call order."""

    def __init__(self, script: list[CompletionResponse | Exception]) -> None:
        self._script = list(script)
        self.calls: list[CompletionRequest] = []

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> ScriptedLLMClient:
        """Not used: `ScriptedLLMClient` is always constructed directly in tests."""
        raise NotImplementedError("ScriptedLLMClient is constructed directly in tests")

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Return (or raise) the next scripted outcome.

        Args:
            request: The completion request (recorded for later assertions).

        Returns:
            The next scripted `CompletionResponse`.

        Raises:
            Exception: The next scripted exception, if one was queued.
        """
        self.calls.append(request)
        outcome = self._script.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class ConcurrencyTrackingLLMClient(LLMClient):
    """An `LLMClient` that records the maximum number of concurrent in-flight calls."""

    def __init__(self, *, delay_seconds: float = 0.02) -> None:
        self._delay_seconds = delay_seconds
        self._current = 0
        self.max_concurrent = 0
        self.call_count = 0

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> ConcurrencyTrackingLLMClient:
        """Not used: `ConcurrencyTrackingLLMClient` is always constructed directly in tests."""
        raise NotImplementedError("ConcurrencyTrackingLLMClient is constructed directly in tests")

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Track concurrent in-flight calls, then return a fixed response.

        Args:
            request: The completion request (unused beyond concurrency tracking).

        Returns:
            A fixed `CompletionResponse`.
        """
        self._current += 1
        self.call_count += 1
        self.max_concurrent = max(self.max_concurrent, self._current)
        await asyncio.sleep(self._delay_seconds)
        self._current -= 1
        return make_response()


class CancelAfterNCallsLLMClient(LLMClient):
    """An `LLMClient` that sets a cancellation event after `n` calls."""

    def __init__(self, event: asyncio.Event, n: int) -> None:
        self._event = event
        self._n = n
        self._count = 0

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> CancelAfterNCallsLLMClient:
        """Not used: `CancelAfterNCallsLLMClient` is always constructed directly in tests."""
        raise NotImplementedError("CancelAfterNCallsLLMClient is constructed directly in tests")

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Return a fixed response, setting the cancellation event after `n` calls.

        Args:
            request: The completion request (unused).

        Returns:
            A fixed `CompletionResponse`.
        """
        self._count += 1
        if self._count >= self._n:
            self._event.set()
        return make_response()
