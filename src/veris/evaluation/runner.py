"""Generic, task-agnostic evaluation orchestration.

`EvaluationRunner` knows nothing about email classification or any other
specific task: dataset loading and LLM request construction are delegated
to a registered `TaskHandler`, execution concurrency/batching/cancellation
to `PredictionExecutor`, scoring to registered `Metric` plugins, and
persistence to an injected `ArtifactRepository`.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from datetime import UTC, datetime

from veris.evaluation import metrics as _metrics  # noqa: F401  (triggers metric self-registration)
from veris.evaluation import (
    tasks as _tasks,  # noqa: F401  (triggers task handler self-registration)
)
from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.execution import PredictionExecutor
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.metrics.registry import get_metric_class
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import EvaluationResult, EvaluationSummary, MetricResult
from veris.evaluation.task_registry import get_task_handler
from veris.llm.base import LLMClient
from veris.llm.config import get_llm_settings
from veris.llm.factory import LLMFactory
from veris.llm.pricing import pricing_from_settings
from veris.prompts import create_default_prompt_loader
from veris.prompts.loader import PromptLoader

_LOGGER = logging.getLogger(__name__)

_DEFAULT_CONCURRENCY = 5
_DEFAULT_BATCH_SIZE = 20


class EvaluationRunner:
    """Runs any registered `EvaluationTask` end-to-end and persists its artifacts."""

    def __init__(
        self,
        *,
        llm_factory: LLMFactory | None = None,
        prompt_loader: PromptLoader | None = None,
        artifact_repository: ArtifactRepository | None = None,
    ) -> None:
        """Initialize the runner.

        Args:
            llm_factory: Builds the LLM provider for a task. Defaults to a
                new `LLMFactory` using environment-driven `LLMSettings`.
            prompt_loader: Loads prompt versions. Defaults to the default
                YAML-backed `PromptLoader`.
            artifact_repository: Persists run artifacts. Defaults to
                `FileSystemArtifactRepository`.
        """
        self._llm_factory = llm_factory or LLMFactory()
        self._prompt_loader = prompt_loader or create_default_prompt_loader()
        self._artifact_repository = artifact_repository or FileSystemArtifactRepository()

    async def run(
        self,
        task: EvaluationTask,
        *,
        concurrency: int = _DEFAULT_CONCURRENCY,
        batch_size: int = _DEFAULT_BATCH_SIZE,
        cancellation_event: asyncio.Event | None = None,
    ) -> EvaluationResult:
        """Execute an evaluation task end-to-end and persist its artifacts.

        Args:
            task: The evaluation to run.
            concurrency: Maximum predictions in flight at once.
            batch_size: Number of records submitted together per batch.
            cancellation_event: If set before a batch starts, execution
                stops early and artifacts are still produced for whatever
                predictions completed.

        Returns:
            The full `EvaluationResult`, already persisted as artifacts.

        Raises:
            TaskNotRegisteredError: If `task.task_name` has no registered handler.
            PromptNotFoundError: If the requested (or any) prompt is unavailable.
            DatasetNotFoundError: If the task's dataset is unavailable.
            ProviderNotRegisteredError: If `task.provider` is not registered.
        """
        run_id = str(uuid.uuid4())
        started_at = datetime.now(UTC)
        start_perf = time.perf_counter()
        log_lines = [f"Starting run {run_id} for task '{task.task_name}' (model={task.model})"]
        _LOGGER.info("Starting evaluation run: run_id=%s task=%s", run_id, task.task_name)

        handler = get_task_handler(task.task_name)
        prompt = (
            self._prompt_loader.load(task.prompt_version)
            if task.prompt_version
            else self._prompt_loader.load_latest()
        )
        dataset = handler.load_dataset(task.dataset_version)
        log_lines.append(f"Loaded {len(dataset)} dataset records using prompt {prompt.version}")

        llm_client = self._llm_factory.create(task.provider)
        pricing = pricing_from_settings(get_llm_settings())
        executor = PredictionExecutor(
            concurrency=concurrency, batch_size=batch_size, pricing=pricing
        )

        try:
            predictions = await executor.run(
                dataset=dataset,
                handler=handler,
                prompt=prompt,
                model=task.model,
                llm_client=llm_client,
                cancellation_event=cancellation_event,
                log_lines=log_lines,
            )
        except asyncio.CancelledError:
            _LOGGER.warning("Evaluation run cancelled: run_id=%s", run_id)
            raise

        metric_results = await self._run_metrics(task, predictions, llm_client, log_lines)

        completed_at = datetime.now(UTC)
        successful = sum(1 for p in predictions if p.error is None)
        summary = EvaluationSummary(
            run_id=run_id,
            task_name=task.task_name,
            total_records=len(predictions),
            successful_predictions=successful,
            failed_predictions=len(predictions) - successful,
            metrics=metric_results,
            started_at=started_at,
            completed_at=completed_at,
            duration_seconds=time.perf_counter() - start_perf,
        )
        result = EvaluationResult(
            run_id=run_id, task=task, predictions=predictions, summary=summary, log_lines=log_lines
        )

        manifest = self._artifact_repository.save(result)
        _LOGGER.info(
            "Evaluation run complete: run_id=%s successful=%d/%d artifacts=%s",
            run_id,
            successful,
            len(predictions),
            manifest.artifact_dir,
        )
        return result

    async def _run_metrics(
        self,
        task: EvaluationTask,
        predictions: list[PredictionRecord],
        llm_client: LLMClient,
        log_lines: list[str],
    ) -> list[MetricResult]:
        """Compute every configured metric, skipping (and logging) any that fail.

        Args:
            task: The evaluation task, providing the list of metric names to run.
            predictions: Every prediction produced by the run.
            llm_client: The LLM client to pass to metrics that need one (e.g. a judge).
            log_lines: Progress lines to append to.

        Returns:
            The `MetricResult` for every metric that computed successfully.
        """
        results: list[MetricResult] = []
        for metric_name in task.metrics:
            try:
                metric_cls = get_metric_class(metric_name)
                metric = metric_cls(llm_client=llm_client)
                result = await metric.evaluate(predictions, task=task)
            except Exception:
                _LOGGER.exception("Metric failed and was skipped: metric=%s", metric_name)
                log_lines.append(f"Metric '{metric_name}' failed and was skipped")
                continue
            results.append(result)
            log_lines.append(f"Metric '{metric_name}': {result.value:.4f}")
        return results
