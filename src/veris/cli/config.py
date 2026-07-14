"""`veris config`: print the sanitized, resolved runtime configuration.

Reuses `ConfigService` (`veris.api.services.config_service`) rather than
reassembling the same snapshot a second time — that service has no
FastAPI dependency of its own, so importing it from the CLI does not pull
any web-framework code into this package.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import asdict

from veris.api.services.config_service import ConfigService
from veris.notifications.config import NotificationConfig

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `config` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("config", help="Print the sanitized runtime configuration.")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    """Print the sanitized configuration snapshot as JSON.

    Args:
        args: The parsed CLI arguments (unused; no options today).

    Returns:
        0 on success; the underlying exception propagates to `main()` on failure.
    """
    service = ConfigService(
        auth_mode="none", storage_configured=True, notification_config=NotificationConfig()
    )
    print(json.dumps(asdict(service.get_config()), indent=2, sort_keys=True))
    return 0
