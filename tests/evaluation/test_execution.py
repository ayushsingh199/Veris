"""Tests for PredictionExecutor: concurrency, batching, cancellation, failure isolation."""

from __future__ import annotations

import asyncio

import pytest

from tests.evaluation.conftest import (
    CancelAfterNCallsLLMClient,
    ConcurrencyTrackingLLMClient,
    FakeTaskHandler,
    ScriptedLLMClient,
    make_prompt,
    make_response,
)
from veris.evaluation.execution import PredictionExecutor
from veris.llm.exceptions import ProviderError
from veris.llm.pricing import ModelPricing

_ZERO_PRICING = ModelPricing(input_per_1k=0.0, output_per_1k=0.0)


def _make_executor(*, concurrency: int = 5, batch_size: int = 10) -> PredictionExecutor:
    return PredictionExecutor(concurrency=concurrency, batch_size=batch_size, pricing=_ZERO_PRICING)


def test_constructor_rejects_non_positive_concurrency() -> None:
    """A non-positive concurrency is rejected at construction."""
    with pytest.raises(ValueError, match="concurrency"):
        PredictionExecutor(concurrency=0, batch_size=5, pricing=_ZERO_PRICING)


def test_constructor_rejects_non_positive_batch_size() -> None:
    """A non-positive batch_size is rejected at construction."""
    with pytest.raises(ValueError, match="batch_size"):
        PredictionExecutor(concurrency=5, batch_size=0, pricing=_ZERO_PRICING)


async def test_run_produces_one_prediction_per_record() -> None:
    """Every dataset record produces exactly one PredictionRecord, in order."""
    handler = FakeTaskHandler()
    llm_client = ScriptedLLMClient([make_response("a"), make_response("b"), make_response("a")])
    executor = _make_executor()

    predictions = await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
    )

    assert len(predictions) == 3
    assert all(p.error is None for p in predictions)
    assert [p.actual_output["label"] for p in predictions if p.actual_output] == ["a", "b", "a"]


async def test_run_isolates_individual_provider_failures() -> None:
    """One record's LLMError does not prevent the others from succeeding."""
    handler = FakeTaskHandler()
    llm_client = ScriptedLLMClient([make_response("a"), ProviderError("boom"), make_response("a")])
    executor = _make_executor()

    predictions = await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
    )

    assert len(predictions) == 3
    failed = [p for p in predictions if p.error is not None]
    assert len(failed) == 1
    assert failed[0].error == "boom"
    assert failed[0].actual_output is None


async def test_run_isolates_unexpected_handler_exception() -> None:
    """A bug in TaskHandler.build_request for one record doesn't abort the run."""

    class BrokenHandler(FakeTaskHandler):
        def build_request(self, record, prompt, model):
            if record["id"] == "rec-2":
                raise KeyError("simulated bug")
            return super().build_request(record, prompt, model)

    handler = BrokenHandler()
    llm_client = ScriptedLLMClient([make_response("a"), make_response("a")])
    executor = _make_executor()

    predictions = await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
    )

    assert len(predictions) == 3
    broken = next(p for p in predictions if p.record_id == "rec-2")
    assert broken.error is not None
    assert "Unexpected error" in broken.error


async def test_run_computes_cost_from_pricing() -> None:
    """Prediction cost is computed from the injected pricing and reported token usage."""
    handler = FakeTaskHandler([{"id": "rec-1", "text": "x", "label": "a"}])
    llm_client = ScriptedLLMClient([make_response("a", input_tokens=100, output_tokens=50)])
    pricing = ModelPricing(input_per_1k=0.001, output_per_1k=0.002)
    executor = PredictionExecutor(concurrency=1, batch_size=1, pricing=pricing)

    predictions = await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
    )

    assert predictions[0].estimated_cost == pytest.approx(100 / 1000 * 0.001 + 50 / 1000 * 0.002)


async def test_batch_size_limits_concurrent_calls_independent_of_concurrency() -> None:
    """Only one batch's worth of records are ever in flight at once, regardless of concurrency."""
    handler = FakeTaskHandler([{"id": f"rec-{i}", "text": "x", "label": "a"} for i in range(6)])
    llm_client = ConcurrencyTrackingLLMClient(delay_seconds=0.02)
    executor = _make_executor(concurrency=10, batch_size=2)

    await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
    )

    assert llm_client.max_concurrent <= 2
    assert llm_client.call_count == 6


async def test_concurrency_limits_in_flight_calls_within_a_batch() -> None:
    """The concurrency semaphore bounds in-flight calls even within one large batch."""
    handler = FakeTaskHandler([{"id": f"rec-{i}", "text": "x", "label": "a"} for i in range(6)])
    llm_client = ConcurrencyTrackingLLMClient(delay_seconds=0.02)
    executor = _make_executor(concurrency=2, batch_size=6)

    await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
    )

    assert llm_client.max_concurrent <= 2
    assert llm_client.call_count == 6


async def test_run_stops_early_when_cancellation_event_is_set() -> None:
    """Execution stops before the next batch once the cancellation event is set."""
    handler = FakeTaskHandler([{"id": f"rec-{i}", "text": "x", "label": "a"} for i in range(6)])
    event = asyncio.Event()
    llm_client = CancelAfterNCallsLLMClient(event, n=2)
    executor = _make_executor(batch_size=2)
    log_lines: list[str] = []

    predictions = await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
        cancellation_event=event,
        log_lines=log_lines,
    )

    assert len(predictions) == 2
    assert any("Cancelled" in line for line in log_lines)


async def test_run_ignores_unset_cancellation_event() -> None:
    """A cancellation_event that is never set does not affect execution."""
    handler = FakeTaskHandler([{"id": f"rec-{i}", "text": "x", "label": "a"} for i in range(4)])
    llm_client = ScriptedLLMClient([make_response("a") for _ in range(4)])
    executor = _make_executor(batch_size=2)
    event = asyncio.Event()

    predictions = await executor.run(
        dataset=handler.records,
        handler=handler,
        prompt=make_prompt(),
        model="test-model",
        llm_client=llm_client,
        cancellation_event=event,
    )

    assert len(predictions) == 4
