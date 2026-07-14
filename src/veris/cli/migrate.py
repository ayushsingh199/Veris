"""`veris migrate`: create/update the persistent storage schema."""

from __future__ import annotations

import argparse
import logging

from veris.release import MIGRATION_VERSION, SCHEMA_VERSION
from veris.storage.config import StorageSettings
from veris.storage.database import Database

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `migrate` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("migrate", help="Create/update the persistent storage schema.")
    parser.add_argument(
        "--database-url",
        default=None,
        help="SQLAlchemy URL. Defaults to StorageSettings' own default.",
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    """Create every table that doesn't already exist.

    Args:
        args: The parsed CLI arguments.

    Returns:
        0 on success; the underlying exception propagates to `main()` on failure.
    """
    database_url = args.database_url or StorageSettings().database_url
    Database(database_url).create_schema()
    print(
        f"Schema ready at {database_url} "
        f"(schema_version={SCHEMA_VERSION}, migration_version={MIGRATION_VERSION})"
    )
    return 0
