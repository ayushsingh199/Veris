"""Tests for `NotificationStep`."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_context
from tests.storage.conftest import make_regression_result
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dispatcher import NotificationDispatcher
from veris.notifications.evaluator import AlertEvaluator
from veris.notifications.policies.regression import RegressionAlertPolicy
from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.steps.evaluation import EvaluationStep
from veris.pipeline.steps.notification import NotificationStep


def test_defaults_are_optional_and_named() -> None:
    """NotificationStep is optional (Part B: partial failure recovery) and named 'notification'."""
    step = NotificationStep()
    assert step.name == "notification"
    assert step.required is False


async def test_raises_missing_step_output_without_prior_evaluation() -> None:
    """Running NotificationStep before EvaluationStep raises a clear, typed error."""
    step = NotificationStep(
        evaluator=AlertEvaluator([]), dispatcher=NotificationDispatcher([MockChannel()])
    )
    with pytest.raises(MissingStepOutputError):
        await step.run(make_context())


async def test_no_regression_dispatches_evaluation_completed(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """With no regression comparison, the informational template is sent."""
    channel = MockChannel()
    step = NotificationStep(
        evaluator=AlertEvaluator([RegressionAlertPolicy()]),
        dispatcher=NotificationDispatcher([channel]),
    )
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())

    result = await step.run(context)

    assert len(result.notification_results) == 1
    assert result.notification_results[0].success is True
    assert len(channel.sent) == 1
    assert channel.sent[0].title.startswith("Evaluation Completed:")


async def test_non_pass_regression_dispatches_regression_template(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """A firing RegressionAlertPolicy picks the RegressionTemplate instead."""
    channel = MockChannel()
    step = NotificationStep(
        evaluator=AlertEvaluator([RegressionAlertPolicy()]),
        dispatcher=NotificationDispatcher([channel]),
    )
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())
    assert context.run_metadata is not None
    context.regression_result = make_regression_result(
        baseline_run_id="run-a",
        candidate_run_id=context.evaluation_result.run_id,  # type: ignore[union-attr]
        overall_severity="WARNING",
    )

    await step.run(context)

    assert len(channel.sent) == 1
    assert channel.sent[0].title.startswith("Regression Detected:")
    assert channel.sent[0].severity == "WARNING"
