"""Tests for `veris.observability.diagnostics`."""

from __future__ import annotations

from pathlib import Path

import pytest

from veris.observability import diagnostics


def test_run_diagnostics_returns_the_four_documented_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """run_diagnostics() always returns exactly these four named checks."""
    monkeypatch.chdir(tmp_path)
    checks = diagnostics.run_diagnostics()
    assert [check.name for check in checks] == ["python_version", "settings", "storage", "cache"]


def test_python_version_check_is_healthy_on_the_running_interpreter() -> None:
    """The interpreter running these tests always satisfies Veris's minimum (3.11)."""
    check = diagnostics._check_python_version()
    assert check.healthy is True


def test_settings_check_reports_unhealthy_when_settings_fail_to_load(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A settings-loading failure is reported, not raised."""

    def _raise() -> None:
        raise ValueError("bad env var")

    monkeypatch.setattr(diagnostics, "get_settings", _raise)
    check = diagnostics._check_settings()
    assert check.healthy is False
    assert "bad env var" in check.detail


def test_storage_check_reports_unhealthy_when_the_run_store_cannot_be_created(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A storage failure is reported, not raised."""

    def _raise(*args: object, **kwargs: object) -> None:
        raise RuntimeError("disk full")

    monkeypatch.setattr(diagnostics, "create_default_run_store", _raise)
    check = diagnostics._check_storage()
    assert check.healthy is False
    assert "disk full" in check.detail


def test_storage_check_is_healthy_with_a_working_run_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A reachable run store reports healthy."""
    monkeypatch.chdir(tmp_path)
    check = diagnostics._check_storage()
    assert check.healthy is True


def test_cache_check_is_healthy_when_the_cache_round_trips() -> None:
    """The default (in-memory, in tests) cache round-trips a value successfully."""
    check = diagnostics._check_cache()
    assert check.healthy is True
    assert check.detail == "ok"


def test_cache_check_reports_unhealthy_when_the_cache_raises(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cache failure is reported, not raised."""

    def _raise(*args: object, **kwargs: object) -> None:
        raise RuntimeError("cache unavailable")

    monkeypatch.setattr(diagnostics, "create_default_cache", _raise)
    check = diagnostics._check_cache()
    assert check.healthy is False
    assert "cache unavailable" in check.detail
