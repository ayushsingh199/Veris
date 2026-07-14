"""CLI entrypoint for running an `EvaluationPipeline`, invoked by GitHub Actions workflows.

Composes the pipeline itself (CI-provider agnostic) with an optional
`SCMProvider` (SCM-provider agnostic) purely at this outermost layer — the
one place in Veris allowed to know both exist at once. Any CI runner that
can execute `python -m veris.pipeline` with these flags can drive Veris;
nothing here assumes GitHub Actions specifically except the flag names
chosen to match its environment variables.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from veris.evaluation.models import EvaluationTask
from veris.pipeline import PipelineConfig, PipelineContext, create_default_evaluation_pipeline
from veris.pipeline.markdown import render_pr_comment
from veris.pipeline.models import ExitCode, PipelineResult, PipelineStatus
from veris.pipeline.scm.github import GitHubProvider
from veris.pipeline.scm.models import CheckConclusion, CommitState
from veris.pipeline.scm.provider import SCMProvider
from veris.storage import create_default_run_store

_LOGGER = logging.getLogger(__name__)
_CHECK_NAME = "veris/evaluate"

_COMMIT_STATES = {
    PipelineStatus.SUCCESS: CommitState.SUCCESS,
    PipelineStatus.PARTIAL: CommitState.SUCCESS,
    PipelineStatus.FAILED: CommitState.ERROR,
    PipelineStatus.BLOCKED: CommitState.FAILURE,
    PipelineStatus.SKIPPED: CommitState.ERROR,
}
_CHECK_CONCLUSIONS = {
    PipelineStatus.SUCCESS: CheckConclusion.SUCCESS,
    PipelineStatus.PARTIAL: CheckConclusion.NEUTRAL,
    PipelineStatus.FAILED: CheckConclusion.FAILURE,
    PipelineStatus.BLOCKED: CheckConclusion.FAILURE,
    PipelineStatus.SKIPPED: CheckConclusion.FAILURE,
}


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser.

    Returns:
        A configured `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(prog="veris.pipeline", description=__doc__)
    parser.add_argument("--task-name", required=True, help="Registered task handler name.")
    parser.add_argument("--model", required=True, help="Model identifier to evaluate.")
    parser.add_argument("--provider", default="mock", help="Registered LLM provider name.")
    parser.add_argument("--metrics", required=True, help="Comma-separated registered metric names.")
    parser.add_argument("--prompt-version", default=None, help="Pinned prompt version.")
    parser.add_argument("--dataset-version", default=None, help="Pinned dataset version.")
    parser.add_argument("--branch", required=True, help="The branch this run evaluates.")
    parser.add_argument("--commit-sha", required=True, help="The commit SHA this run evaluates.")
    parser.add_argument(
        "--pr-number", type=int, default=None, help="The pull request number, if any."
    )
    parser.add_argument(
        "--database-url", default=None, help="Enables persistence via this SQLAlchemy URL."
    )
    parser.add_argument(
        "--block-severity", default="CRITICAL", help="Minimum severity that blocks a merge."
    )
    parser.add_argument(
        "--exempt-branch",
        action="append",
        default=[],
        dest="exempt_branches",
        help="A branch exempt from merge blocking (repeatable).",
    )
    parser.add_argument("--github-token", default=None, help="Enables SCM reporting to GitHub.")
    parser.add_argument("--github-repo", default=None, help="Target repository, 'owner/name'.")
    return parser


async def _run_pipeline(args: argparse.Namespace) -> PipelineResult:
    """Build and run the `EvaluationPipeline` from parsed CLI arguments.

    Args:
        args: The parsed command-line arguments.

    Returns:
        The completed `PipelineResult`.
    """
    task = EvaluationTask(
        task_name=args.task_name,
        description=f"CI evaluation for {args.branch}@{args.commit_sha}",
        prompt_version=args.prompt_version,
        dataset_version=args.dataset_version,
        provider=args.provider,
        model=args.model,
        metrics=[name.strip() for name in args.metrics.split(",") if name.strip()],
    )
    context = PipelineContext(
        task=task, branch=args.branch, commit_sha=args.commit_sha, pr_number=args.pr_number
    )
    run_store = create_default_run_store(args.database_url) if args.database_url else None
    config = PipelineConfig()
    config = config.model_copy(
        update={
            "threshold": config.threshold.model_copy(
                update={"block_severity": args.block_severity}
            ),
            "branch_rule": config.branch_rule.model_copy(
                update={"exempt_branches": args.exempt_branches}
            ),
        }
    )
    evaluation_pipeline = create_default_evaluation_pipeline(
        config, run_store=run_store, comparison_repository=run_store
    )
    return await evaluation_pipeline.run(context)


async def _report_to_scm(result: PipelineResult, args: argparse.Namespace) -> None:
    """Report the pipeline outcome back to GitHub, if credentials were provided.

    Args:
        result: The completed pipeline result.
        args: The parsed command-line arguments.
    """
    if not args.github_token or not args.github_repo:
        _LOGGER.info("No GitHub credentials supplied; skipping SCM reporting")
        return
    provider: SCMProvider = GitHubProvider(token=args.github_token, repo=args.github_repo)
    await _post_scm_updates(provider, result, args.pr_number)


async def _post_scm_updates(
    provider: SCMProvider, result: PipelineResult, pr_number: int | None
) -> None:
    """Post a PR comment, commit status, check run, and workflow summary for one result.

    Args:
        provider: The SCM provider to report through.
        result: The completed pipeline result.
        pr_number: The pull request number to comment on, if any.
    """
    context = result.context
    body = render_pr_comment(
        task_name=context.task.task_name,
        candidate_run_id=(context.evaluation_result.run_id if context.evaluation_result else "n/a"),
        baseline_run_id=(
            context.regression_result.summary.baseline_run_id if context.regression_result else None
        ),
        regression=context.regression_result,
        report_url=context.report_url,
    )
    if pr_number is not None:
        await provider.post_pr_comment(pr_number=pr_number, body=body)

    description = f"Veris: {result.status.value} (exit code {result.exit_code.value})"
    await provider.set_commit_status(
        commit_sha=context.commit_sha,
        state=_COMMIT_STATES.get(result.status, CommitState.ERROR),
        description=description,
        context=_CHECK_NAME,
    )
    await provider.create_check_run(
        commit_sha=context.commit_sha,
        name=_CHECK_NAME,
        conclusion=_CHECK_CONCLUSIONS.get(result.status, CheckConclusion.FAILURE),
        title=description,
        summary=body,
    )
    await provider.set_workflow_summary(summary=description)


def main(argv: list[str] | None = None) -> int:
    """Run the evaluation pipeline end-to-end and return its process exit code.

    Args:
        argv: Command-line arguments, excluding the program name. Defaults
            to `sys.argv[1:]`.

    Returns:
        The pipeline's `ExitCode` value, suitable for `sys.exit()`.
    """
    args = build_arg_parser().parse_args(argv)
    try:
        result = asyncio.run(_run_pipeline(args))
    except Exception:
        _LOGGER.exception("Pipeline run failed to complete")
        return int(ExitCode.PIPELINE_FAILED)

    print(f"Pipeline status: {result.status.value} (exit code {result.exit_code.value})")
    try:
        asyncio.run(_report_to_scm(result, args))
    except Exception:  # SCM reporting is best-effort; it never changes the pipeline's own exit code
        _LOGGER.exception("SCM reporting failed; pipeline exit code is unaffected")

    return int(result.exit_code)


if __name__ == "__main__":
    sys.exit(main())
