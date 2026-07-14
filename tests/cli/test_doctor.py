"""Tests for `veris doctor`."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from veris.cli import doctor
from veris.observability.diagnostics import DiagnosticCheck


def test_run_returns_zero_when_every_check_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """All-healthy diagnostics exit 0 and print an [OK] line per check."""
    monkeypatch.chdir(tmp_path)
    exit_code = doctor.run(argparse.Namespace())
    output = capsys.readouterr().out

    assert exit_code == 0
    assert "[OK]" in output
    assert "[FAIL]" not in output


def test_run_returns_one_when_any_check_fails(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A single failing check makes the whole command exit 1."""
    fake_checks = [
        DiagnosticCheck(name="python_version", healthy=True, detail="3.11.0"),
        DiagnosticCheck(name="storage", healthy=False, detail="boom"),
    ]
    monkeypatch.setattr(doctor, "run_diagnostics", lambda: fake_checks)

    exit_code = doctor.run(argparse.Namespace())
    output = capsys.readouterr().out

    assert exit_code == 1
    assert "[FAIL] storage: boom" in output
