"""`veris serve`: run the Veris REST API with uvicorn."""

from __future__ import annotations

import argparse
import logging

import uvicorn

_LOGGER = logging.getLogger(__name__)


def register(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    """Register the `serve` subcommand.

    Args:
        subparsers: The top-level CLI's subparsers action.
    """
    parser = subparsers.add_parser("serve", help="Run the Veris REST API.")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host. Defaults to 0.0.0.0.")
    parser.add_argument("--port", type=int, default=8000, help="Bind port. Defaults to 8000.")
    parser.add_argument(
        "--reload", action="store_true", help="Enable auto-reload (development only)."
    )
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> int:
    """Run the Veris API server. Blocks until the server shuts down.

    Args:
        args: The parsed CLI arguments.

    Returns:
        Always 0 — `uvicorn.run` blocks until a graceful shutdown (SIGINT/SIGTERM).
    """
    _LOGGER.info("Starting Veris API: host=%s port=%d reload=%s", args.host, args.port, args.reload)
    uvicorn.run(
        "veris.api:create_app",
        factory=True,
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
    return 0
