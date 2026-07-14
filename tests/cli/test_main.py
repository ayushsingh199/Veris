"""Tests for the top-level `veris` CLI dispatcher (`veris.cli.main`/`build_arg_parser`)."""

from __future__ import annotations

import argparse

import pytest

from veris import cli


def test_build_arg_parser_registers_every_subcommand() -> None:
    """Every documented subcommand is registered."""
    parser = cli.build_arg_parser()
    subparsers_action = next(
        action for action in parser._actions if isinstance(action, argparse._SubParsersAction)
    )
    assert set(subparsers_action.choices) == {
        "serve",
        "evaluate",
        "report",
        "migrate",
        "config",
        "worker",
        "version",
        "doctor",
    }


def test_main_requires_a_subcommand() -> None:
    """Calling with no subcommand exits non-zero (argparse's own required-subparser behavior)."""
    with pytest.raises(SystemExit):
        cli.main([])


def test_main_dispatches_to_the_matched_subcommand_handler(monkeypatch: pytest.MonkeyPatch) -> None:
    """main() calls the handler set_defaults() attached for the chosen subcommand."""
    monkeypatch.setattr(cli.version_command, "run", lambda args: 0)
    assert cli.main(["version"]) == 0


def test_main_returns_one_when_a_handler_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """An unhandled exception from a subcommand handler is caught and reported as exit code 1."""

    def _boom(args: argparse.Namespace) -> int:
        raise RuntimeError("boom")

    monkeypatch.setattr(cli.version_command, "run", _boom)
    assert cli.main(["version"]) == 1
