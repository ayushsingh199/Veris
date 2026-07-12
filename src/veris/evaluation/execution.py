"""Async prediction execution: concurrency, batching, cancellation, failure isolation.

Split out from `EvaluationRunner` because these are independently testable
concerns. `PredictionExecutor` knows nothing about any specific task —
only about `TaskHandler`'s generic interface.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

from veris.evaluation.models import PredictionRecord
from veris.evaluation.task_handler import TaskHandler
from veris.llm.base import LLMClient
from veris.llm.exceptions import LLMError
from veris.llm.pricing import ModelPricing, calculate_cost
from veris.prompts.models import PromptConfig

_LOGGER = logging.getLogger(__name__)


class PredictionExecutor:
    """Executes predictions for a dataset with bounded concurrency and batching.

    Individual prediction failures never raise — they become a
    `PredictionRecord` with `error` set, so one bad record cannot abort an
    entire evaluation run.
    """

    def __init__(self, *, concurrency: int, batch_size: int, pricing: ModelPricing) -> None:
        """Initialize the executor.

        Args:
            concurrency: Maximum number of predictions in flight at once.
            batch_size: Number of records submitted together per batch.
            pricing: Per-1,000-token pricing used to compute prediction cost.

        Raises:
            ValueError: If `concurrency` or `batch_size` is not positive.
        """
        if concurrency <= 0:
            raise ValueError(f"concurrency must be positive, got {concurrency}")
        if batch_size <= 0:
            raise ValueError(f"batch_size must be positive, got {batch_size}")
        self._concurrency = concurrency
        self._batch_size = batch_size
        self._pricing = pricing

    async def run(
        self,
        *,
        dataset: list[dict[str, Any]],
        handler: TaskHandler,
        prompt: PromptConfig,
        model: str,
        llm_client: LLMClient,
        cancellation_event: asyncio.Event | None = None,
        log_lines: list[str] | None = None,
    ) -> list[PredictionRecord]:
        """Run predictions for every record in `dataset`.

        Args:
            dataset: Task-agnostic dataset records (from `TaskHandler.load_dataset`).
            handler: The task handler used to build requests and expected outputs.
            prompt: The prompt configuration to use for every request.
            model: The model identifier to request from the provider.
            llm_client: The LLM client to issue completions through.
            cancellation_event: If set before a batch starts, execution stops
                and whatever predictions were already collected are returned.
            log_lines: Optional list to append human-readable progress lines to.

        Returns:
            One `PredictionRecord` per processed record (successes and failures).
        """
        sink = log_lines if log_lines is not None else []
        semaphore = asyncio.Semaphore(self._concurrency)
        predictions: list[PredictionRecord] = []

        for start in range(0, len(dataset), self._batch_size):
            if cancellation_event is not None and cancellation_event.is_set():
                _LOGGER.warning(
                    "Evaluation cancelled after %d/%d records", len(predictions), len(dataset)
                )
                sink.append(f"Cancelled after {len(predictions)}/{len(dataset)} records")
                break

            batch = dataset[start : start + self._batch_size]
            batch_results = await asyncio.gather(
                *(
                    self._predict_one(record, handler, prompt, model, llm_client, semaphore)
                    for record in batch
                )
            )
            predictions.extend(batch_results)
            for record, prediction in zip(batch, batch_results, strict=True):
                status = "OK" if prediction.error is None else f"FAILED: {prediction.error}"
                sink.append(f"{handler.record_id(record)} -> {status}")

        return predictions

    async def _predict_one(
        self,
        record: dict[str, Any],
        handler: TaskHandler,
        prompt: PromptConfig,
        model: str,
        llm_client: LLMClient,
        semaphore: asyncio.Semaphore,
    ) -> PredictionRecord:
        """Run a single prediction, isolating any failure into the returned record.

        Args:
            record: One task-agnostic dataset record.
            handler: The task handler for request-building and expected output.
            prompt: The prompt configuration to use.
            model: The model identifier to request.
            llm_client: The LLM client to issue the completion through.
            semaphore: Bounds concurrent in-flight predictions.

        Returns:
            A `PredictionRecord`; failures are represented via its `error`
            field rather than a raised exception.
        """
        record_id = handler.record_id(record)
        expected = handler.expected_output(record)
        async with semaphore:
            try:
                request = handler.build_request(record, prompt, model)
                response = await llm_client.complete(request)
            except LLMError as exc:
                _LOGGER.warning("Prediction failed: record_id=%s error=%s", record_id, exc)
                return PredictionRecord(
                    record_id=record_id,
                    input=record,
                    expected_output=expected,
                    error=str(exc),
                    timestamp=datetime.now(UTC),
                )
            except Exception as exc:  # isolate any handler/provider bug per-record
                _LOGGER.exception("Unexpected prediction failure: record_id=%s", record_id)
                return PredictionRecord(
                    record_id=record_id,
                    input=record,
                    expected_output=expected,
                    error=f"Unexpected error: {exc}",
                    timestamp=datetime.now(UTC),
                )

        cost = calculate_cost(response.input_tokens, response.output_tokens, self._pricing)
        return PredictionRecord(
            record_id=record_id,
            input=record,
            expected_output=expected,
            actual_output=response.parsed.model_dump(mode="json"),
            latency_ms=response.latency_ms,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            total_tokens=response.total_tokens,
            estimated_cost=cost,
            timestamp=datetime.now(UTC),
        )
