"""Tests for `veris config`."""

from __future__ import annotations

import argparse
import json

import pytest

from veris.cli import config


def test_run_prints_a_sanitized_json_snapshot(capsys: pytest.CaptureFixture[str]) -> None:
    """run() prints the config snapshot as JSON, with secrets only as booleans."""
    exit_code = config.run(argparse.Namespace())
    output = capsys.readouterr().out

    assert exit_code == 0
    snapshot = json.loads(output)
    assert "environment" in snapshot
    assert "auth_mode" in snapshot
    assert snapshot["auth_mode"] == "none"
    assert "notifications_slack_configured" in snapshot
