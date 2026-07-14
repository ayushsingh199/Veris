"""Tests for `RegressionStep`."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_context
from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.steps.evaluation import EvaluationStep
from veris.pipeline.steps.regression import RegressionStep
from veris.regression.baseline.previous_run import PreviousRunStrategy
from veris.regression.engine import RegressionEngine
from veris.regression.history import ArtifactRunHistoryRepository
from veris.regression.rules.accuracy_drop import AccuracyDropRule


def _make_engine(artifact_repository: ArtifactRepository) -> RegressionEngine:
    history_repository = ArtifactRunHistoryRepository(artifact_repository)
    return RegressionEngine(
        artifact_repository=artifact_repository,
        baseline_strategy=PreviousRunStrategy(history_repository),
        rules=[AccuracyDropRule()],
    )


def test_defaults_are_required_and_named() -> None:
    """RegressionStep is required and named 'regression'."""
    step = RegressionStep()
    assert step.name == "regression"
    assert step.required is True


async def test_raises_missing_step_output_without_prior_evaluation() -> None:
    """Running RegressionStep before EvaluationStep raises a clear, typed error."""
    step = RegressionStep()
    with pytest.raises(MissingStepOutputError):
        await step.run(make_context())


async def test_first_ever_run_has_no_baseline_and_does_not_fail(
    evaluation_runner: EvaluationRunner, artifact_repository: ArtifactRepository
) -> None:
    """A task's first run has no baseline; RegressionStep leaves regression_result None."""
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())

    step = RegressionStep(_make_engine(artifact_repository))
    result = await step.run(context)

    assert result.regression_result is None


async def test_second_run_resolves_previous_run_baseline(
    evaluation_runner: EvaluationRunner, artifact_repository: ArtifactRepository
) -> None:
    """A task's second run compares against its first via PreviousRunStrategy."""
    evaluation_step = EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    )
    regression_step = RegressionStep(_make_engine(artifact_repository))

    first_context = await evaluation_step.run(make_context())
    await regression_step.run(first_context)
    first_run_id = first_context.evaluation_result.run_id  # type: ignore[union-attr]

    second_context = await evaluation_step.run(make_context())
    result = await regression_step.run(second_context)

    assert result.regression_result is not None
    assert result.regression_result.summary.baseline_run_id == first_run_id
    assert result.regression_result.summary.candidate_run_id == (
        second_context.evaluation_result.run_id  # type: ignore[union-attr]
    )
