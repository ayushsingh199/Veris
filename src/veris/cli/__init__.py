"""Veris CLI: `serve`, `evaluate`, `report`, `migrate`, `config`, `worker`, `version`, `doctor`.

Every subcommand is a thin wrapper over composition roots defined
elsewhere (`create_default_run_store`, `EvaluationRunner`,
`create_default_job_queue`, ...), mirroring `veris.pipeline.__main__`'s
existing "CLI wires together existing engines" convention. This package
is the one place `argparse` combines every subsystem into a single
entrypoint; installed as the `veris` console script (see `pyproject.toml`).
"""

from __future__ import annotations

import argparse
import logging
import sys

from veris.cli import config as config_command
from veris.cli import doctor as doctor_command
from veris.cli import evaluate as evaluate_command
from veris.cli import migrate as migrate_command
from veris.cli import report as report_command
from veris.cli import serve as serve_command
from veris.cli import version as version_command
from veris.cli import worker as worker_command
from veris.logging_config import configure_logging

_LOGGER = logging.getLogger(__name__)

_COMMAND_MODULES = (
    serve_command,
    evaluate_command,
    report_command,
    migrate_command,
    config_command,
    worker_command,
    version_command,
    doctor_command,
)


def build_arg_parser() -> argparse.ArgumentParser:
    """Build the top-level `veris` CLI argument parser.

    Returns:
        A configured `argparse.ArgumentParser` with every subcommand registered.
    """
    parser = argparse.ArgumentParser(prog="veris", description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command_module in _COMMAND_MODULES:
        command_module.register(subparsers)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the `veris` CLI and return its process exit code.

    Args:
        argv: Command-line arguments, excluding the program name. Defaults
            to `sys.argv[1:]`.

    Returns:
        The exit code returned by the dispatched subcommand, or 1 if it
        raised an unhandled exception.
    """
    configure_logging()
    args = build_arg_parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except Exception:
        _LOGGER.exception("Command failed: command=%s", args.command)
        return 1


if __name__ == "__main__":
    sys.exit(main())
