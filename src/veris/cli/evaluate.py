"""`veris evaluate`: run one evaluation task and print its results."""

from __future__ import annotations

import argparse
import asyncio
import logging

from veris.evaluation.models import EvaluationTask
from veris.evaluation.results import EvaluationResult
from veris.evaluation.runner import EvaluationRunner
from veris.storage import create_default_run_store

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `evaluate` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("evaluate", help="Run one evaluation task.")
    parser.add_argument("--task-name", required=True, help="Registered task handler name.")
    parser.add_argument("--model", required=True, help="Model identifier to evaluate.")
    parser.add_argument("--provider", default="mock", help="Registered LLM provider name.")
    parser.add_argument("--metrics", required=True, help="Comma-separated registered metric names.")
    parser.add_argument("--prompt-version", default=None, help="Pinned prompt version.")
    parser.add_argument("--dataset-version", default=None, help="Pinned dataset version.")
    parser.add_argument(
        "--database-url", default=None, help="Persist the result via this SQLAlchemy URL."
    )
    parser.set_defaults(handler=run)


async def _evaluate(args: argparse.Namespace) -> EvaluationResult:
    """Build and run the evaluation task described by parsed CLI arguments.

    Args:
        args: The parsed CLI arguments.

    Returns:
        The completed `EvaluationResult`.
    """
    task = EvaluationTask(
        task_name=args.task_name,
        description=f"CLI evaluation of {args.task_name}",
        prompt_version=args.prompt_version,
        dataset_version=args.dataset_version,
        provider=args.provider,
        model=args.model,
        metrics=[name.strip() for name in args.metrics.split(",") if name.strip()],
    )
    result = await EvaluationRunner().run(task)
    if args.database_url:
        create_default_run_store(args.database_url).save_run(result)
    return result


def run(args: argparse.Namespace) -> int:
    """Run one evaluation task and print a summary of its results.

    Args:
        args: The parsed CLI arguments.

    Returns:
        0 on success; the underlying exception propagates to `main()` on failure.
    """
    result = asyncio.run(_evaluate(args))
    print(
        f"Run {result.run_id}: "
        f"{result.summary.successful_predictions}/{result.summary.total_records} succeeded"
    )
    for metric in result.summary.metrics:
        print(f"  {metric.metric_name}: {metric.value:.4f}")
    return 0
