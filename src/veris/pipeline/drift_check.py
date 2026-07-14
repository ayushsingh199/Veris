"""CLI entrypoint for scheduled drift detection, invoked by `nightly.yml`.

Pure composition: `DriftEngine`, `create_default_dispatcher`, and
`SlowDriftWarningTemplate` are all unchanged Phase 9 building blocks, read
against `RunStore` history from Phase 7. No drift logic is duplicated —
this module only wires existing pieces together behind a CLI, mirroring
`veris.pipeline.__main__`.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys

from veris.notifications import create_default_dispatcher
from veris.notifications.drift import DriftEngine
from veris.notifications.templates.drift_warning import SlowDriftWarningTemplate
from veris.storage import create_default_run_store

_LOGGER = logging.getLogger(__name__)
_DEFAULT_METRICS = ("accuracy", "latency", "cost")


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser.

    Returns:
        A configured `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(prog="veris.pipeline.drift_check", description=__doc__)
    parser.add_argument("--task-name", required=True, help="Task to analyze for drift.")
    parser.add_argument(
        "--database-url", required=True, help="SQLAlchemy URL to read run history from."
    )
    parser.add_argument(
        "--metric",
        action="append",
        dest="metrics",
        default=[],
        help="Metric to analyze (repeatable). Defaults to accuracy, latency, cost.",
    )
    return parser


async def _check_drift(task_name: str, database_url: str, metrics: list[str]) -> bool:
    """Analyze each metric's drift over a task's run history and notify on degradation.

    Args:
        task_name: The task to analyze.
        database_url: The SQLAlchemy URL to read run history from.
        metrics: The metric names to analyze.

    Returns:
        True if any metric was found to be degrading.
    """
    run_store = create_default_run_store(database_url)
    history = run_store.query_runs(task_name=task_name)
    engine = DriftEngine()
    dispatcher = create_default_dispatcher()

    any_degrading = False
    for metric_name in metrics:
        result = engine.analyze(history, metric_name=metric_name)
        if result is None:
            _LOGGER.info("Not enough history to analyze drift: metric=%s", metric_name)
            continue
        if result.is_degrading:
            any_degrading = True
            await dispatcher.dispatch(SlowDriftWarningTemplate(result).render())
    return any_degrading


def main(argv: list[str] | None = None) -> int:
    """Run a scheduled drift check and notify on any degrading metric.

    Args:
        argv: Command-line arguments, excluding the program name. Defaults
            to `sys.argv[1:]`.

    Returns:
        `0` unconditionally — drift monitoring is informational and never
        fails the workflow; degrading metrics are reported via notification,
        not via a non-zero exit code.
    """
    args = build_arg_parser().parse_args(argv)
    metrics = args.metrics or list(_DEFAULT_METRICS)
    try:
        any_degrading = asyncio.run(_check_drift(args.task_name, args.database_url, metrics))
    except Exception:
        _LOGGER.exception("Drift check failed to complete")
        return 0
    print(
        f"Drift detected for task={args.task_name}"
        if any_degrading
        else f"No degrading drift detected for task={args.task_name}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
