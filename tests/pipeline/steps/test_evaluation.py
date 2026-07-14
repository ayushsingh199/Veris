"""Tests for `EvaluationStep`."""

from __future__ import annotations

from tests.pipeline.conftest import make_context
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.pipeline.steps.evaluation import EvaluationStep


def test_defaults_are_required_and_named() -> None:
    """EvaluationStep is required and named 'evaluation'."""
    step = EvaluationStep()
    assert step.name == "evaluation"
    assert step.required is True


async def test_run_populates_result_manifest_and_metadata(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """A successful run sets evaluation_result, artifact_manifest, and run_metadata."""
    step = EvaluationStep(runner=evaluation_runner, artifact_repository=artifact_repository)
    context = make_context()

    result = await step.run(context)

    assert result.evaluation_result is not None
    assert result.evaluation_result.task.task_name == context.task.task_name
    assert result.artifact_manifest is not None
    assert result.artifact_manifest.run_id == result.evaluation_result.run_id

    assert result.run_metadata is not None
    assert result.run_metadata.run_id == result.evaluation_result.run_id
    assert result.run_metadata.task_name == result.evaluation_result.summary.task_name
    assert result.run_metadata.model == context.task.model
    assert result.run_metadata.provider == context.task.provider
    assert result.run_metadata.total_records == result.evaluation_result.summary.total_records
    assert result.run_metadata.artifact_dir == result.artifact_manifest.artifact_dir
    assert result.run_metadata.metric_values == {
        m.metric_name: m.value for m in result.evaluation_result.summary.metrics
    }
    assert result.run_metadata.labels == []
    assert result.run_metadata.schema_version is None


async def test_returns_the_same_context_instance(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """The step mutates and returns the same context object it was given."""
    step = EvaluationStep(runner=evaluation_runner, artifact_repository=artifact_repository)
    context = make_context()
    result = await step.run(context)
    assert result is context
