"""`veris report`: generate the HTML report for a persisted run."""

from __future__ import annotations

import argparse
import asyncio
import logging

from veris.jobs.handlers.reporting import run_reporting_job

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `report` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("report", help="Generate the HTML report for a persisted run.")
    parser.add_argument("--run-id", required=True, help="The persisted run to report on.")
    parser.add_argument("--database-url", default=None, help="SQLAlchemy URL to read the run from.")
    parser.add_argument("--output-dir", default="reports", help="Directory to write the report to.")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    """Build a run's HTML report and write it to disk.

    Args:
        args: The parsed CLI arguments.

    Returns:
        0 on success; the underlying exception propagates to `main()` on failure.
    """
    payload = {
        "run_id": args.run_id,
        "database_url": args.database_url,
        "output_dir": args.output_dir,
    }
    outcome = asyncio.run(run_reporting_job(payload))
    print(f"Report written: {outcome['report_path']}")
    return 0
