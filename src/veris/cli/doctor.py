"""`veris doctor`: run runtime diagnostics and report pass/fail per check."""

from __future__ import annotations

import argparse
import logging

from veris.observability.diagnostics import run_diagnostics

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `doctor` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("doctor", help="Run runtime diagnostics.")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    """Run every diagnostic check and print a pass/fail summary.

    Args:
        args: The parsed CLI arguments (unused; no options today).

    Returns:
        0 if every check passed; 1 if any check failed.
    """
    checks = run_diagnostics()
    all_healthy = True
    for check in checks:
        symbol = "OK" if check.healthy else "FAIL"
        print(f"[{symbol}] {check.name}: {check.detail}")
        all_healthy = all_healthy and check.healthy
    return 0 if all_healthy else 1
