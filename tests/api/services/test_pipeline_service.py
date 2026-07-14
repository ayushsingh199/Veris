"""Tests for `PipelineService`, against a real (small) `EvaluationPipeline`."""

from __future__ import annotations

from tests.pipeline.conftest import make_context
from veris.api.services.pipeline_service import PipelineService
from veris.pipeline.evaluation_pipeline import EvaluationPipeline
from veris.pipeline.merge_policy import MergePolicy
from veris.pipeline.models import PipelineContext, PipelineResult, PipelineStatus
from veris.pipeline.pipeline import Pipeline
from veris.pipeline.step import PipelineStep


class _AlwaysSucceedsStep(PipelineStep):
    """A trivial step that always succeeds, for a fast PipelineService test."""

    name = "noop"
    required = True

    async def run(self, context: PipelineContext) -> PipelineContext:
        return context


async def test_run_delegates_to_the_wrapped_pipeline() -> None:
    """PipelineService.run() runs the wrapped EvaluationPipeline and returns its result."""
    pipeline = Pipeline([_AlwaysSucceedsStep()])
    evaluation_pipeline = EvaluationPipeline(pipeline, MergePolicy())
    service = PipelineService(evaluation_pipeline)

    result: PipelineResult = await service.run(make_context())

    assert result.status == PipelineStatus.SUCCESS
