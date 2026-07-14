"""`EvaluationPipeline`: composes a generic `Pipeline` with merge-blocking semantics.

Composition, not inheritance: `EvaluationPipeline` holds a `Pipeline` and a
`MergePolicy` rather than subclassing `Pipeline`, so the two concerns —
"run steps with partial failure recovery" and "should this comparison block
a merge" — stay independently testable.
"""

from __future__ import annotations

import logging

from veris.pipeline.merge_policy import MergePolicy
from veris.pipeline.models import ExitCode, PipelineContext, PipelineResult, PipelineStatus
from veris.pipeline.pipeline import Pipeline

_LOGGER = logging.getLogger(__name__)


class EvaluationPipeline:
    """Runs an evaluation `Pipeline` and applies merge-blocking to its regression result."""

    def __init__(self, pipeline: Pipeline, merge_policy: MergePolicy) -> None:
        """Initialize the evaluation pipeline.

        Args:
            pipeline: The generic step orchestrator to run.
            merge_policy: Decides whether the resulting comparison, if any,
                should block a merge on `context.branch`.
        """
        self._pipeline = pipeline
        self._merge_policy = merge_policy

    async def run(self, context: PipelineContext) -> PipelineResult:
        """Run the wrapped pipeline, then apply merge-blocking on top of its outcome.

        Args:
            context: The initial pipeline context to run steps against.

        Returns:
            The `Pipeline`'s own `PipelineResult` when it failed outright or
            produced no regression comparison. Otherwise the same result
            with `status`/`exit_code` refined: `BLOCKED` +
            `MERGE_BLOCKED` if the `MergePolicy` blocks the branch,
            `REGRESSION_DETECTED` if the comparison is non-PASS but not
            blocked, or the original `SUCCESS` otherwise.
        """
        result = await self._pipeline.run(context)
        if result.status == PipelineStatus.FAILED:
            return result

        regression = result.context.regression_result
        if regression is None:
            return result

        decision = self._merge_policy.evaluate(
            branch=result.context.branch,
            overall_severity=regression.summary.overall_severity,
        )
        if decision.should_block:
            _LOGGER.warning(
                "Merge blocked: branch=%s reason=%s", result.context.branch, decision.reason
            )
            return result.model_copy(
                update={"status": PipelineStatus.BLOCKED, "exit_code": ExitCode.MERGE_BLOCKED}
            )

        if regression.summary.overall_severity != "PASS":
            return result.model_copy(update={"exit_code": ExitCode.REGRESSION_DETECTED})

        return result
