"""Tests for `veris version`."""

from __future__ import annotations

import argparse
import json

import pytest

from veris.cli import version
from veris.release import get_release_info


def test_run_prints_release_info_as_json(capsys: pytest.CaptureFixture[str]) -> None:
    """run() prints the release metadata as a JSON object."""
    exit_code = version.run(argparse.Namespace())
    output = json.loads(capsys.readouterr().out)

    assert exit_code == 0
    assert output["version"] == get_release_info().version
    assert "schema_version" in output
    assert "migration_version" in output
