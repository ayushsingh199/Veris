"""Tests for `veris serve`."""

from __future__ import annotations

import argparse
from typing import Any

import pytest
import uvicorn

from veris.cli import serve


def test_run_invokes_uvicorn_with_the_factory_and_parsed_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """run() forwards host/port/reload to uvicorn.run against the app factory."""
    captured: dict[str, Any] = {}

    def _fake_run(app: str, **kwargs: Any) -> None:
        captured["app"] = app
        captured.update(kwargs)

    monkeypatch.setattr(uvicorn, "run", _fake_run)

    args = argparse.Namespace(host="127.0.0.1", port=9000, reload=True)
    exit_code = serve.run(args)

    assert exit_code == 0
    assert captured["app"] == "veris.api:create_app"
    assert captured["factory"] is True
    assert captured["host"] == "127.0.0.1"
    assert captured["port"] == 9000
    assert captured["reload"] is True


def test_register_adds_the_serve_subparser_with_defaults() -> None:
    """The registered subparser defaults host/port/reload sensibly."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    serve.register(subparsers)

    args = parser.parse_args(["serve"])
    assert args.host == "0.0.0.0"
    assert args.port == 8000
    assert args.reload is False
