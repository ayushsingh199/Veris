"""`veris version`: print release/build metadata."""

from __future__ import annotations

import argparse
import json
import logging

from veris.release import get_release_info

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `version` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("version", help="Print release/build metadata.")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    """Print this build's release metadata as JSON.

    Args:
        args: The parsed CLI arguments (unused; no options today).

    Returns:
        Always 0.
    """
    print(json.dumps(get_release_info().model_dump(), indent=2, sort_keys=True))
    return 0
