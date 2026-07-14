"""`Pipeline`: runs an ordered list of `PipelineStep`s with partial failure recovery.

Knows nothing about evaluation, regression, or GitHub — it only knows how
to run steps in order, isolate each one's failure, and decide whether the
whole run counts as SUCCESS, FAILED, or PARTIAL. `EvaluationPipeline` layers
merge-blocking semantics on top of this generic orchestrator.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.pipeline.models import (
    ExitCode,
    PipelineContext,
    PipelineResult,
    PipelineStatus,
    StepResult,
)
from veris.pipeline.step import PipelineStep

_LOGGER = logging.getLogger(__name__)


class Pipeline:
    """Executes an ordered list of `PipelineStep`s against one `PipelineContext`."""

    def __init__(self, steps: list[PipelineStep]) -> None:
        """Initialize the pipeline.

        Args:
            steps: The steps to run, in order.

        Raises:
            ValueError: If `steps` is empty.
        """
        if not steps:
            raise ValueError("steps must not be empty")
        self._steps = steps

    async def run(self, context: PipelineContext) -> PipelineResult:
        """Run every step in order, isolating failures per step.

        A required step's failure halts execution: every remaining step is
        recorded as SKIPPED and the overall status is FAILED. An optional
        step's failure is recorded but does not stop the run; if every
        other step succeeds, the overall status is PARTIAL rather than
        SUCCESS.

        Args:
            context: The initial pipeline context to run steps against.

        Returns:
            The `PipelineResult`, including one `StepResult` per step and
            the final, possibly-partially-populated `context`.
        """
        started_at = datetime.now(UTC)
        step_results: list[StepResult] = []
        has_required_failure = False
        has_optional_failure = False

        for step in self._steps:
            if has_required_failure:
                now = datetime.now(UTC)
                step_results.append(
                    StepResult(
                        step_name=step.name,
                        status=PipelineStatus.SKIPPED,
                        started_at=now,
                        completed_at=now,
                    )
                )
                continue

            step_started = datetime.now(UTC)
            try:
                context = await step.run(context)
            except Exception as exc:  # isolate step failures; Pipeline decides what happens next
                _LOGGER.exception(
                    "Pipeline step failed: step=%s required=%s", step.name, step.required
                )
                step_results.append(
                    StepResult(
                        step_name=step.name,
                        status=PipelineStatus.FAILED,
                        started_at=step_started,
                        completed_at=datetime.now(UTC),
                        error=str(exc),
                    )
                )
                if step.required:
                    has_required_failure = True
                else:
                    has_optional_failure = True
                continue

            step_results.append(
                StepResult(
                    step_name=step.name,
                    status=PipelineStatus.SUCCESS,
                    started_at=step_started,
                    completed_at=datetime.now(UTC),
                )
            )

        status, exit_code = self._resolve_outcome(has_required_failure, has_optional_failure)
        completed_at = datetime.now(UTC)
        _LOGGER.info("Pipeline run complete: status=%s steps=%d", status.value, len(step_results))
        return PipelineResult(
            status=status,
            exit_code=exit_code,
            context=context,
            step_results=step_results,
            started_at=started_at,
            completed_at=completed_at,
        )

    @staticmethod
    def _resolve_outcome(
        has_required_failure: bool, has_optional_failure: bool
    ) -> tuple[PipelineStatus, ExitCode]:
        """Resolve the overall status/exit code from what happened during the run.

        Args:
            has_required_failure: Whether any required step failed.
            has_optional_failure: Whether any optional step failed.

        Returns:
            The `(PipelineStatus, ExitCode)` pair summarizing the run.
        """
        if has_required_failure:
            return PipelineStatus.FAILED, ExitCode.PIPELINE_FAILED
        if has_optional_failure:
            return PipelineStatus.PARTIAL, ExitCode.SUCCESS
        return PipelineStatus.SUCCESS, ExitCode.SUCCESS
