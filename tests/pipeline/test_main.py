"""Tests for the `veris.pipeline.__main__` CLI entrypoint.

`_run_pipeline` is monkeypatched in the `main()` tests: `create_default_evaluation_pipeline()`
resolves prompts/datasets/artifacts relative to the process's current working
directory with no CLI override, so exercising it for real would either
require chdir-ing into the real repository root or writing to it — neither
of which any other test in this suite does. `_post_scm_updates` has no such
dependency and is exercised directly against a `MockSCMProvider`.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime

import pytest

from tests.pipeline.conftest import make_context
from veris.pipeline import __main__ as pipeline_main
from veris.pipeline.config import PipelineConfig
from veris.pipeline.models import ExitCode, PipelineContext, PipelineResult, PipelineStatus
from veris.pipeline.scm.mock import MockSCMProvider
from veris.storage.run_store import RunStore


def _parse(argv: list[str]) -> argparse.Namespace:
    return pipeline_main.build_arg_parser().parse_args(argv)


def _base_argv() -> list[str]:
    return [
        "--task-name",
        "email_classification",
        "--model",
        "gpt-4o-mini",
        "--metrics",
        "accuracy,latency",
        "--branch",
        "feature/x",
        "--commit-sha",
        "abc123",
    ]


class _CapturingEvaluationPipeline:
    """A fake EvaluationPipeline that records the context it was run with."""

    def __init__(self) -> None:
        self.received_context: PipelineContext | None = None

    async def run(self, context: PipelineContext) -> PipelineResult:
        self.received_context = context
        now = datetime.now(UTC)
        return PipelineResult(
            status=PipelineStatus.SUCCESS,
            exit_code=ExitCode.SUCCESS,
            context=context,
            step_results=[],
            started_at=now,
            completed_at=now,
        )


def test_run_pipeline_builds_task_and_context_from_args(monkeypatch: pytest.MonkeyPatch) -> None:
    """_run_pipeline builds an EvaluationTask/PipelineContext from CLI args and runs it."""
    fake_pipeline = _CapturingEvaluationPipeline()
    captured_kwargs: dict[str, RunStore | None] = {}
    captured_config: PipelineConfig | None = None

    def fake_create_default_evaluation_pipeline(
        config: PipelineConfig, **kwargs: RunStore | None
    ) -> _CapturingEvaluationPipeline:
        nonlocal captured_config
        captured_config = config
        captured_kwargs.update(kwargs)
        return fake_pipeline

    monkeypatch.setattr(
        pipeline_main, "create_default_evaluation_pipeline", fake_create_default_evaluation_pipeline
    )
    args = _parse(
        [
            *_base_argv(),
            "--pr-number",
            "9",
            "--block-severity",
            "WARNING",
            "--exempt-branch",
            "experimental/x",
        ]
    )

    result = asyncio.run(pipeline_main._run_pipeline(args))

    assert result.status == PipelineStatus.SUCCESS
    context = fake_pipeline.received_context
    assert context is not None
    assert context.task.task_name == "email_classification"
    assert context.task.metrics == ["accuracy", "latency"]
    assert context.branch == "feature/x"
    assert context.pr_number == 9
    assert captured_config is not None
    assert captured_config.threshold.block_severity == "WARNING"
    assert captured_config.branch_rule.exempt_branches == ["experimental/x"]
    assert captured_kwargs["run_store"] is None


def test_missing_required_arguments_exits() -> None:
    """Omitting a required flag causes argparse to exit non-zero."""
    with pytest.raises(SystemExit):
        _parse([])


def test_parses_defaults() -> None:
    """provider/block-severity default sensibly; list-valued flags default empty."""
    args = _parse(_base_argv())
    assert args.provider == "mock"
    assert args.prompt_version is None
    assert args.pr_number is None
    assert args.block_severity == "CRITICAL"
    assert args.exempt_branches == []
    assert args.github_token is None


def test_exempt_branch_is_repeatable() -> None:
    """--exempt-branch can be given multiple times, accumulating a list."""
    args = _parse(
        [*_base_argv(), "--exempt-branch", "experimental/a", "--exempt-branch", "experimental/b"]
    )
    assert args.exempt_branches == ["experimental/a", "experimental/b"]


def test_parses_pr_number_as_int() -> None:
    """--pr-number is parsed as an int, not a string."""
    args = _parse([*_base_argv(), "--pr-number", "42"])
    assert args.pr_number == 42


def _make_result(
    status: PipelineStatus, exit_code: ExitCode, *, pr_number: int | None = None
) -> PipelineResult:
    now = datetime.now(UTC)
    return PipelineResult(
        status=status,
        exit_code=exit_code,
        context=make_context(pr_number=pr_number),
        step_results=[],
        started_at=now,
        completed_at=now,
    )


async def test_report_to_scm_skips_without_credentials() -> None:
    """With no --github-token/--github-repo, SCM reporting is a no-op."""
    args = _parse(_base_argv())
    await pipeline_main._report_to_scm(_make_result(PipelineStatus.SUCCESS, ExitCode.SUCCESS), args)
    # No assertion needed beyond "did not raise" / "did not attempt a real request".


async def test_report_to_scm_builds_github_provider_when_credentials_given(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With credentials given, a GitHubProvider is built and used — never a real network call."""
    provider = MockSCMProvider()
    monkeypatch.setattr(pipeline_main, "GitHubProvider", lambda *, token, repo: provider)

    args = _parse([*_base_argv(), "--github-token", "tok", "--github-repo", "acme/widgets"])
    await pipeline_main._report_to_scm(_make_result(PipelineStatus.SUCCESS, ExitCode.SUCCESS), args)

    assert len(provider.commit_statuses) == 1
    assert len(provider.check_runs) == 1
    assert len(provider.workflow_summaries) == 1


async def test_post_scm_updates_posts_status_check_and_summary_without_pr() -> None:
    """Without a pr_number, no comment is posted but status/check/summary still are."""
    provider = MockSCMProvider()
    result = _make_result(PipelineStatus.SUCCESS, ExitCode.SUCCESS)

    await pipeline_main._post_scm_updates(provider, result, None)

    assert provider.posted_comments == []
    assert len(provider.commit_statuses) == 1
    assert len(provider.check_runs) == 1
    assert len(provider.workflow_summaries) == 1


async def test_post_scm_updates_posts_comment_when_pr_number_given() -> None:
    """With a pr_number, a PR comment is posted using render_pr_comment's output."""
    provider = MockSCMProvider()
    result = _make_result(PipelineStatus.SUCCESS, ExitCode.SUCCESS, pr_number=7)

    await pipeline_main._post_scm_updates(provider, result, 7)

    assert len(provider.posted_comments) == 1
    pr_number, body = provider.posted_comments[0]
    assert pr_number == 7
    assert "NO BASELINE" in body  # no regression_result on this synthetic context


@pytest.mark.parametrize(
    ("status", "expected_state", "expected_conclusion"),
    [
        (PipelineStatus.SUCCESS, "success", "success"),
        (PipelineStatus.BLOCKED, "failure", "failure"),
        (PipelineStatus.FAILED, "error", "failure"),
        (PipelineStatus.PARTIAL, "success", "neutral"),
    ],
)
async def test_post_scm_updates_maps_status_to_commit_state_and_conclusion(
    status: PipelineStatus, expected_state: str, expected_conclusion: str
) -> None:
    """Every overall PipelineStatus maps to a sensible CommitState/CheckConclusion pair."""
    provider = MockSCMProvider()
    result = _make_result(status, ExitCode.SUCCESS)

    await pipeline_main._post_scm_updates(provider, result, None)

    _, state, _, _ = provider.commit_statuses[0]
    _, _, conclusion, _, _ = provider.check_runs[0]
    assert state.value == expected_state
    assert conclusion.value == expected_conclusion


def test_main_returns_pipeline_failed_when_run_pipeline_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An exception building/running the pipeline maps to ExitCode.PIPELINE_FAILED."""

    async def _boom(args: argparse.Namespace) -> PipelineResult:
        raise RuntimeError("boom")

    monkeypatch.setattr(pipeline_main, "_run_pipeline", _boom)
    exit_code = pipeline_main.main(_base_argv())
    assert exit_code == int(ExitCode.PIPELINE_FAILED)


def test_main_returns_pipelines_own_exit_code_on_success(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """main() prints the status and returns the pipeline's own exit code."""

    async def _fake_run_pipeline(args: argparse.Namespace) -> PipelineResult:
        return _make_result(PipelineStatus.SUCCESS, ExitCode.SUCCESS)

    monkeypatch.setattr(pipeline_main, "_run_pipeline", _fake_run_pipeline)
    exit_code = pipeline_main.main(_base_argv())

    assert exit_code == int(ExitCode.SUCCESS)
    assert "Pipeline status: success" in capsys.readouterr().out


def test_main_reports_to_scm_when_credentials_given(monkeypatch: pytest.MonkeyPatch) -> None:
    """When SCM reporting itself raises, main() still returns the pipeline's exit code."""

    async def _fake_run_pipeline(args: argparse.Namespace) -> PipelineResult:
        return _make_result(PipelineStatus.BLOCKED, ExitCode.MERGE_BLOCKED)

    async def _boom(result: PipelineResult, args: argparse.Namespace) -> None:
        raise RuntimeError("network is down")

    monkeypatch.setattr(pipeline_main, "_run_pipeline", _fake_run_pipeline)
    monkeypatch.setattr(pipeline_main, "_report_to_scm", _boom)

    exit_code = pipeline_main.main(
        [*_base_argv(), "--github-token", "tok", "--github-repo", "acme/widgets"]
    )
    assert exit_code == int(ExitCode.MERGE_BLOCKED)
