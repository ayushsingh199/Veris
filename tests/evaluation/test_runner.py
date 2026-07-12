"""Integration tests for EvaluationRunner: task-agnostic orchestration.

Uses `FakeTaskHandler` (not `EmailClassificationTaskHandler`) for most
tests, deliberately, to demonstrate the runner works for a task that has
nothing to do with email classification. One test at the bottom exercises
the real `email_classification` task end-to-end for good measure.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from tests.evaluation.conftest import (
    CancelAfterNCallsLLMClient,
    FakeTaskHandler,
    ScriptedLLMClient,
    make_response,
)
from tests.llm.conftest import write_prompt
from veris.evaluation.exceptions import TaskNotRegisteredError
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.models import EvaluationTask
from veris.evaluation.runner import EvaluationRunner
from veris.evaluation.task_registry import register_task_handler
from veris.llm.base import CompletionRequest, CompletionResponse, LLMClient
from veris.llm.config import LLMSettings
from veris.llm.factory import LLMFactory
from veris.prompts.loader import PromptLoader
from veris.prompts.yaml_repository import YamlPromptRepository

register_task_handler("fake_eval_task", FakeTaskHandler())


class _SlowLLMClient(LLMClient):
    """An LLMClient whose complete() never returns before being cancelled."""

    @classmethod
    def from_settings(cls, settings: LLMSettings) -> _SlowLLMClient:
        raise NotImplementedError

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        await asyncio.sleep(10)
        return make_response()


class _StaticLLMFactory:
    """A stand-in for LLMFactory that always returns a fixed LLMClient."""

    def __init__(self, client: LLMClient) -> None:
        self._client = client

    def create(self, provider_name: str | None = None) -> LLMClient:
        return self._client


def _make_runner(tmp_path: Path, llm_client: LLMClient) -> EvaluationRunner:
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir(exist_ok=True)
    write_prompt(prompts_dir, "v1.yaml")
    artifacts_dir = tmp_path / "artifacts"
    return EvaluationRunner(
        llm_factory=_StaticLLMFactory(llm_client),  # type: ignore[arg-type]
        prompt_loader=PromptLoader(YamlPromptRepository(prompts_dir)),
        artifact_repository=FileSystemArtifactRepository(artifacts_dir),
    )


async def test_run_produces_full_result_and_writes_artifacts(tmp_path: Path) -> None:
    """A successful run produces a complete EvaluationResult and persists artifacts."""
    llm_client = ScriptedLLMClient([make_response("a"), make_response("b"), make_response("a")])
    runner = _make_runner(tmp_path, llm_client)
    task = EvaluationTask(
        task_name="fake_eval_task",
        description="test run",
        model="test-model",
        metrics=["accuracy", "latency"],
    )

    result = await runner.run(task)

    assert result.summary.total_records == 3
    assert result.summary.successful_predictions == 3
    assert result.summary.failed_predictions == 0
    assert {m.metric_name for m in result.summary.metrics} == {"accuracy", "latency"}

    run_dir = tmp_path / "artifacts" / result.run_id
    for filename in [
        "predictions.json",
        "metrics.json",
        "summary.json",
        "metadata.json",
        "logs.txt",
    ]:
        assert (run_dir / filename).is_file()


async def test_run_raises_for_unregistered_task(tmp_path: Path) -> None:
    """An unknown task_name raises TaskNotRegisteredError before any predictions run."""
    llm_client = ScriptedLLMClient([])
    runner = _make_runner(tmp_path, llm_client)
    task = EvaluationTask(
        task_name="does-not-exist", description="x", model="test-model", metrics=["accuracy"]
    )

    with pytest.raises(TaskNotRegisteredError):
        await runner.run(task)


async def test_run_isolates_prediction_failures_in_summary(tmp_path: Path) -> None:
    """Failed predictions are counted separately and don't abort the run."""
    from veris.llm.exceptions import ProviderError

    llm_client = ScriptedLLMClient([make_response("a"), ProviderError("boom"), make_response("a")])
    runner = _make_runner(tmp_path, llm_client)
    task = EvaluationTask(
        task_name="fake_eval_task", description="test", model="test-model", metrics=["accuracy"]
    )

    result = await runner.run(task)

    assert result.summary.successful_predictions == 2
    assert result.summary.failed_predictions == 1


async def test_run_skips_unregistered_metric_and_continues(tmp_path: Path) -> None:
    """A misspelled/unregistered metric is skipped, and the run still completes."""
    llm_client = ScriptedLLMClient([make_response("a"), make_response("b"), make_response("a")])
    runner = _make_runner(tmp_path, llm_client)
    task = EvaluationTask(
        task_name="fake_eval_task",
        description="test",
        model="test-model",
        metrics=["accuracy", "not-a-real-metric"],
    )

    result = await runner.run(task)

    assert [m.metric_name for m in result.summary.metrics] == ["accuracy"]
    assert any("failed" in line.lower() for line in result.log_lines)


async def test_run_respects_cancellation_and_still_produces_artifacts(tmp_path: Path) -> None:
    """Cancelling mid-run stops early but still writes artifacts for partial results."""
    handler = FakeTaskHandler([{"id": f"rec-{i}", "text": "x", "label": "a"} for i in range(6)])
    register_task_handler("fake_eval_task_cancel", handler)
    event = asyncio.Event()
    llm_client = CancelAfterNCallsLLMClient(event, n=2)
    runner = _make_runner(tmp_path, llm_client)
    task = EvaluationTask(
        task_name="fake_eval_task_cancel",
        description="test",
        model="test-model",
        metrics=["accuracy"],
    )

    result = await runner.run(task, batch_size=2, cancellation_event=event)

    assert result.summary.total_records == 2
    run_dir = tmp_path / "artifacts" / result.run_id
    assert (run_dir / "predictions.json").is_file()


async def test_run_propagates_real_task_cancellation(tmp_path: Path) -> None:
    """A genuine asyncio.CancelledError from an external task.cancel() propagates."""
    register_task_handler("fake_eval_task_slow", FakeTaskHandler())
    runner = _make_runner(tmp_path, _SlowLLMClient())
    task = EvaluationTask(
        task_name="fake_eval_task_slow",
        description="test",
        model="test-model",
        metrics=["accuracy"],
    )

    run_task = asyncio.ensure_future(runner.run(task))
    await asyncio.sleep(0.01)
    run_task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await run_task


async def test_run_uses_pinned_prompt_version(tmp_path: Path) -> None:
    """task.prompt_version pins a specific prompt rather than using the latest."""
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")
    write_prompt(prompts_dir, "v2.yaml", version="v2", created_at="2026-06-01T00:00:00Z")
    llm_client = ScriptedLLMClient([make_response("a"), make_response("b"), make_response("a")])
    runner = EvaluationRunner(
        llm_factory=_StaticLLMFactory(llm_client),  # type: ignore[arg-type]
        prompt_loader=PromptLoader(YamlPromptRepository(prompts_dir)),
        artifact_repository=FileSystemArtifactRepository(tmp_path / "artifacts"),
    )
    task = EvaluationTask(
        task_name="fake_eval_task",
        description="test",
        model="test-model",
        metrics=["accuracy"],
        prompt_version="v1",
    )

    result = await runner.run(task)

    assert result.summary.total_records == 3


async def test_run_with_real_email_classification_task(tmp_path: Path) -> None:
    """End-to-end: the real email_classification task runs via the mock provider."""
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    write_prompt(prompts_dir, "v1.yaml")
    runner = EvaluationRunner(
        llm_factory=LLMFactory(),
        prompt_loader=PromptLoader(YamlPromptRepository(prompts_dir)),
        artifact_repository=FileSystemArtifactRepository(tmp_path / "artifacts"),
    )
    task = EvaluationTask(
        task_name="email_classification",
        description="real dataset smoke test",
        provider="mock",
        model="gpt-4o-mini",
        metrics=["accuracy", "category_accuracy"],
    )

    result = await runner.run(task, concurrency=10, batch_size=25)

    assert result.summary.total_records >= 90
    assert result.summary.successful_predictions == result.summary.total_records
