"""Tests for `veris report`."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from tests.storage.conftest import make_result
from veris.cli import report
from veris.storage import create_default_run_store


def test_run_generates_a_report_and_prints_its_path(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """run() writes the HTML report and prints where it landed."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    create_default_run_store(database_url).save_run(make_result("run-1"))
    output_dir = tmp_path / "reports"

    args = argparse.Namespace(run_id="run-1", database_url=database_url, output_dir=str(output_dir))
    exit_code = report.run(args)

    assert exit_code == 0
    assert (output_dir / "run-1.html").is_file()
    assert "Report written" in capsys.readouterr().out


def test_register_requires_run_id() -> None:
    """--run-id is required."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    report.register(subparsers)

    with pytest.raises(SystemExit):
        parser.parse_args(["report"])


def test_register_defaults_output_dir_to_reports() -> None:
    """--output-dir defaults to 'reports'."""
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    report.register(subparsers)

    args = parser.parse_args(["report", "--run-id", "run-1"])
    assert args.output_dir == "reports"
