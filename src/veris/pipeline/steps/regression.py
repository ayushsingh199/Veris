"""`RegressionStep`: compares the just-evaluated run against its resolved baseline.

Wraps `RegressionEngine` — no diffing or rule logic lives here. A brand
new task with no prior runs is an expected, non-fatal state (there is
nothing to regress against yet), so `BaselineNotFoundError` is caught and
treated as "no comparison available", not a step failure; every other
exception (e.g. missing candidate artifacts) still propagates and fails
the pipeline, since this step is required.
"""

from __future__ import annotations

import logging

from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep
from veris.regression import create_default_regression_engine
from veris.regression.engine import RegressionEngine
from veris.regression.exceptions import BaselineNotFoundError

_LOGGER = logging.getLogger(__name__)


class RegressionStep(PipelineStep):
    """Compares the pipeline's candidate run against a resolved baseline, if one exists."""

    name = "regression"
    required = True

    def __init__(self, engine: RegressionEngine | None = None) -> None:
        """Initialize the step.

        Args:
            engine: Resolves a baseline and evaluates regression rules.
                Defaults to `create_default_regression_engine()`.
        """
        self._engine = engine or create_default_regression_engine()

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Compare the candidate run against its baseline, if one can be resolved.

        Args:
            context: The pipeline state so far; must already have
                `evaluation_result` set by `EvaluationStep`.

        Returns:
            `context` with `regression_result` set, or left `None` if no
            baseline exists yet for this task.

        Raises:
            MissingStepOutputError: If `EvaluationStep` has not run yet.
            ArtifactNotFoundError: If the candidate run's artifacts are missing.
        """
        evaluation_result = context.evaluation_result
        if evaluation_result is None:
            raise MissingStepOutputError(
                "RegressionStep requires EvaluationStep to have populated "
                "context.evaluation_result first"
            )

        try:
            context.regression_result = self._engine.compare(
                task_name=context.task.task_name,
                candidate_run_id=evaluation_result.run_id,
            )
        except BaselineNotFoundError:
            _LOGGER.info(
                "No baseline available yet for task=%s; skipping regression comparison",
                context.task.task_name,
            )
            context.regression_result = None
        return context
