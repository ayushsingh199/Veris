"""Tests for `PersistenceStep`."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_context
from tests.storage.conftest import make_regression_result
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.steps.evaluation import EvaluationStep
from veris.pipeline.steps.persistence import PersistenceStep
from veris.storage.sqlite import SQLiteRunStore


def test_defaults_are_optional_and_named() -> None:
    """PersistenceStep is optional (Part B: partial failure recovery) and named 'persistence'."""
    step = PersistenceStep()
    assert step.name == "persistence"
    assert step.required is False


async def test_raises_missing_step_output_without_prior_evaluation() -> None:
    """Running PersistenceStep before EvaluationStep raises a clear, typed error."""
    step = PersistenceStep()
    with pytest.raises(MissingStepOutputError):
        await step.run(make_context())


async def test_no_run_store_configured_is_a_noop(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """With no run_store, the step leaves the in-memory metadata EvaluationStep derived alone."""
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())
    original_run_metadata = context.run_metadata

    step = PersistenceStep()
    result = await step.run(context)

    assert result.run_metadata is original_run_metadata
    assert result.history == []


async def test_saves_run_and_refreshes_metadata_and_history(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
) -> None:
    """With a run_store configured, run_metadata is overwritten by the persisted copy."""
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())

    step = PersistenceStep(run_store=store, tags=("baseline",))
    result = await step.run(context)

    assert result.run_metadata is not None
    assert result.run_metadata.labels == ["baseline"]
    assert result.run_metadata.schema_version is not None
    assert [run.run_id for run in result.history] == [result.run_metadata.run_id]
    assert store.get_run_metadata(result.evaluation_result.run_id).run_id == (  # type: ignore[union-attr]
        result.evaluation_result.run_id  # type: ignore[union-attr]
    )


async def test_saves_comparison_when_regression_result_present(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
) -> None:
    """A non-None regression_result is persisted via the comparison_repository."""
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())
    context.regression_result = make_regression_result(
        baseline_run_id="run-a", candidate_run_id=context.evaluation_result.run_id  # type: ignore[union-attr]
    )

    step = PersistenceStep(run_store=store, comparison_repository=store)
    await step.run(context)

    assert len(store.list_comparisons(task_name="email_classification")) == 1
