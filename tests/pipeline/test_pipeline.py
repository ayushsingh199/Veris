"""Tests for `Pipeline`: ordering, isolation, and partial failure recovery."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_context
from veris.pipeline.models import ExitCode, PipelineContext, PipelineStatus
from veris.pipeline.pipeline import Pipeline
from veris.pipeline.step import PipelineStep


class _RecordingStep(PipelineStep):
    """Appends its name to context.history's task_name-keyed marker via a class list."""

    def __init__(self, name: str, *, required: bool = True, calls: list[str] | None = None) -> None:
        self.name = name
        self.required = required
        self._calls = calls if calls is not None else []

    async def run(self, context: PipelineContext) -> PipelineContext:
        self._calls.append(self.name)
        return context


class _FailingStep(PipelineStep):
    """Always raises."""

    def __init__(self, name: str, *, required: bool = True) -> None:
        self.name = name
        self.required = required

    async def run(self, context: PipelineContext) -> PipelineContext:
        raise RuntimeError(f"{self.name} exploded")


def test_construction_rejects_empty_steps() -> None:
    """A Pipeline with no steps is a configuration error."""
    with pytest.raises(ValueError, match="must not be empty"):
        Pipeline([])


async def test_runs_every_step_in_order() -> None:
    """Steps run in the order given, each in sequence."""
    calls: list[str] = []
    pipeline = Pipeline(
        [_RecordingStep("first", calls=calls), _RecordingStep("second", calls=calls)]
    )
    result = await pipeline.run(make_context())
    assert calls == ["first", "second"]
    assert result.status == PipelineStatus.SUCCESS
    assert result.exit_code == ExitCode.SUCCESS
    assert [sr.step_name for sr in result.step_results] == ["first", "second"]
    assert all(sr.status == PipelineStatus.SUCCESS for sr in result.step_results)


async def test_required_step_failure_halts_and_skips_remaining() -> None:
    """A required step's failure halts the run; every later step is SKIPPED."""
    calls: list[str] = []
    pipeline = Pipeline(
        [
            _RecordingStep("first", calls=calls),
            _FailingStep("boom", required=True),
            _RecordingStep("never", calls=calls),
        ]
    )
    result = await pipeline.run(make_context())

    assert calls == ["first"]
    assert result.status == PipelineStatus.FAILED
    assert result.exit_code == ExitCode.PIPELINE_FAILED
    statuses = {sr.step_name: sr.status for sr in result.step_results}
    assert statuses["first"] == PipelineStatus.SUCCESS
    assert statuses["boom"] == PipelineStatus.FAILED
    assert statuses["never"] == PipelineStatus.SKIPPED

    boom_result = next(sr for sr in result.step_results if sr.step_name == "boom")
    assert boom_result.error is not None and "exploded" in boom_result.error


async def test_optional_step_failure_yields_partial_but_keeps_running() -> None:
    """An optional step's failure doesn't stop the run; overall status is PARTIAL."""
    calls: list[str] = []
    pipeline = Pipeline(
        [
            _RecordingStep("first", calls=calls),
            _FailingStep("flaky", required=False),
            _RecordingStep("last", calls=calls),
        ]
    )
    result = await pipeline.run(make_context())

    assert calls == ["first", "last"]
    assert result.status == PipelineStatus.PARTIAL
    assert result.exit_code == ExitCode.SUCCESS
    statuses = {sr.step_name: sr.status for sr in result.step_results}
    assert statuses["flaky"] == PipelineStatus.FAILED
    assert statuses["last"] == PipelineStatus.SUCCESS


async def test_context_threads_through_every_step() -> None:
    """Each step receives the context returned by the previous one."""

    class _AppendStep(PipelineStep):
        name = "append"
        required = True

        def __init__(self, value: str) -> None:
            self.value = value

        async def run(self, context: PipelineContext) -> PipelineContext:
            context.resolved_prompt_version = (context.resolved_prompt_version or "") + self.value
            return context

    pipeline = Pipeline([_AppendStep("a"), _AppendStep("b"), _AppendStep("c")])
    result = await pipeline.run(make_context())
    assert result.context.resolved_prompt_version == "abc"
