"""`veris worker`: run a background job `Worker` until interrupted (graceful shutdown)."""

from __future__ import annotations

import argparse
import asyncio
import logging
import signal

from veris.jobs import Worker, create_default_job_queue, create_default_job_runner

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `worker` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("worker", help="Run a background job worker.")
    parser.set_defaults(handler=run)


async def _run_worker() -> None:
    """Run a `Worker` until SIGINT/SIGTERM requests a graceful stop."""
    queue = create_default_job_queue()
    runner = create_default_job_runner()
    worker = Worker(queue, runner)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, worker.stop)

    await worker.run_forever()


def run(args: argparse.Namespace) -> int:
    """Run a job worker until it receives a shutdown signal.

    Args:
        args: The parsed CLI arguments (unused; no options today).

    Returns:
        Always 0 — a signal-triggered stop is a normal, graceful exit.
    """
    _LOGGER.info("Starting Veris worker")
    asyncio.run(_run_worker())
    _LOGGER.info("Veris worker stopped")
    return 0
