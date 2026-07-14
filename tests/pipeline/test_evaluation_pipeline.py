"""Tests for `EvaluationPipeline`: merge-blocking layered on top of `Pipeline`."""

from __future__ import annotations

from tests.pipeline.conftest import make_context
from tests.storage.conftest import make_regression_result
from veris.pipeline.evaluation_pipeline import EvaluationPipeline
from veris.pipeline.merge_policy import MergePolicy
from veris.pipeline.models import ExitCode, PipelineContext, PipelineStatus
from veris.pipeline.pipeline import Pipeline
from veris.pipeline.step import PipelineStep


class _SetRegressionStep(PipelineStep):
    """Sets context.regression_result to a fixed value."""

    name = "set_regression"
    required = True

    def __init__(self, severity: str | None) -> None:
        self._severity = severity

    async def run(self, context: PipelineContext) -> PipelineContext:
        if self._severity is not None:
            context.regression_result = make_regression_result(
                baseline_run_id="run-a", candidate_run_id="run-b", overall_severity=self._severity
            )
        return context


class _FailingStep(PipelineStep):
    """Always raises; used to simulate an upstream pipeline failure."""

    name = "boom"
    required = True

    async def run(self, context: PipelineContext) -> PipelineContext:
        raise RuntimeError("boom")


def _evaluation_pipeline(
    severity: str | None, *, merge_policy: MergePolicy | None = None
) -> EvaluationPipeline:
    pipeline = Pipeline([_SetRegressionStep(severity)])
    return EvaluationPipeline(pipeline, merge_policy or MergePolicy())


async def test_passthrough_when_pipeline_failed() -> None:
    """A FAILED underlying pipeline result is returned unchanged."""
    pipeline = Pipeline([_FailingStep()])
    evaluation_pipeline = EvaluationPipeline(pipeline, MergePolicy())
    result = await evaluation_pipeline.run(make_context())
    assert result.status == PipelineStatus.FAILED
    assert result.exit_code == ExitCode.PIPELINE_FAILED


async def test_passthrough_when_no_regression_result() -> None:
    """SUCCESS with no regression_result stays SUCCESS (e.g. first-ever run)."""
    evaluation_pipeline = _evaluation_pipeline(None)
    result = await evaluation_pipeline.run(make_context())
    assert result.status == PipelineStatus.SUCCESS
    assert result.exit_code == ExitCode.SUCCESS


async def test_pass_severity_stays_success() -> None:
    """A PASS-severity comparison doesn't change the outcome."""
    evaluation_pipeline = _evaluation_pipeline("PASS")
    result = await evaluation_pipeline.run(make_context())
    assert result.status == PipelineStatus.SUCCESS
    assert result.exit_code == ExitCode.SUCCESS


async def test_warning_below_threshold_reports_regression_detected() -> None:
    """A non-PASS comparison that isn't blocked still reports REGRESSION_DETECTED."""
    evaluation_pipeline = _evaluation_pipeline("WARNING")  # default policy blocks only CRITICAL
    result = await evaluation_pipeline.run(make_context())
    assert result.status == PipelineStatus.SUCCESS
    assert result.exit_code == ExitCode.REGRESSION_DETECTED


async def test_critical_severity_blocks_merge() -> None:
    """A CRITICAL comparison is blocked by the default merge policy."""
    evaluation_pipeline = _evaluation_pipeline("CRITICAL")
    result = await evaluation_pipeline.run(make_context())
    assert result.status == PipelineStatus.BLOCKED
    assert result.exit_code == ExitCode.MERGE_BLOCKED


async def test_exempt_branch_is_not_blocked_even_when_critical() -> None:
    """An exempt branch bypasses merge blocking regardless of severity."""
    policy = MergePolicy(exempt_branches=["experimental/x"])
    evaluation_pipeline = _evaluation_pipeline("CRITICAL", merge_policy=policy)
    context = make_context(branch="experimental/x")
    result = await evaluation_pipeline.run(context)
    assert result.status == PipelineStatus.SUCCESS
    assert result.exit_code == ExitCode.REGRESSION_DETECTED
