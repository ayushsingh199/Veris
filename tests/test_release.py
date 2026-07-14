"""Tests for `veris.release`."""

from __future__ import annotations

import subprocess

import pytest

import veris
from veris import release


def test_get_release_info_reports_the_package_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reported version always matches `veris.__version__`."""
    monkeypatch.delenv("VERIS_GIT_SHA", raising=False)
    monkeypatch.delenv("VERIS_BUILD_TIMESTAMP", raising=False)
    monkeypatch.setattr(release, "_detect_git_sha", lambda: None)

    info = release.get_release_info()

    assert info.version == veris.__version__


def test_get_release_info_reports_fixed_schema_and_migration_versions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """schema_version/migration_version always match the module constants."""
    monkeypatch.setattr(release, "_detect_git_sha", lambda: None)
    info = release.get_release_info()
    assert info.schema_version == release.SCHEMA_VERSION
    assert info.migration_version == release.MIGRATION_VERSION


def test_get_release_info_prefers_the_env_var_git_sha(monkeypatch: pytest.MonkeyPatch) -> None:
    """VERIS_GIT_SHA wins over local git detection when set."""
    monkeypatch.setenv("VERIS_GIT_SHA", "deadbeef")
    monkeypatch.setattr(release, "_detect_git_sha", lambda: "should-not-be-used")

    info = release.get_release_info()

    assert info.git_sha == "deadbeef"


def test_get_release_info_falls_back_to_git_detection(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without VERIS_GIT_SHA, the local git checkout is queried instead."""
    monkeypatch.delenv("VERIS_GIT_SHA", raising=False)
    monkeypatch.setattr(release, "_detect_git_sha", lambda: "abc1234")

    info = release.get_release_info()

    assert info.git_sha == "abc1234"


def test_get_release_info_reports_the_env_var_build_timestamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """VERIS_BUILD_TIMESTAMP, when set, is reported verbatim."""
    monkeypatch.setenv("VERIS_BUILD_TIMESTAMP", "2026-07-13T00:00:00Z")
    info = release.get_release_info()
    assert info.build_timestamp == "2026-07-13T00:00:00Z"


def test_get_release_info_reports_none_build_timestamp_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without VERIS_BUILD_TIMESTAMP, build_timestamp is None, not a placeholder string."""
    monkeypatch.delenv("VERIS_BUILD_TIMESTAMP", raising=False)
    info = release.get_release_info()
    assert info.build_timestamp is None


def test_detect_git_sha_returns_none_when_git_is_not_installed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing `git` binary degrades to None instead of raising."""

    def _raise(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(subprocess, "run", _raise)
    assert release._detect_git_sha() is None


def test_detect_git_sha_returns_none_when_not_a_git_checkout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A non-zero exit from git (not a repo) degrades to None instead of raising."""

    def _raise(*args: object, **kwargs: object) -> None:
        raise subprocess.CalledProcessError(128, ["git"])

    monkeypatch.setattr(subprocess, "run", _raise)
    assert release._detect_git_sha() is None


def test_detect_git_sha_returns_none_on_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """A hanging git command degrades to None instead of blocking indefinitely."""

    def _raise(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(cmd=["git"], timeout=2.0)

    monkeypatch.setattr(subprocess, "run", _raise)
    assert release._detect_git_sha() is None


def test_detect_git_sha_returns_the_short_sha_on_success(monkeypatch: pytest.MonkeyPatch) -> None:
    """A successful git invocation returns its trimmed stdout."""

    class _FakeCompletedProcess:
        stdout = "abc1234\n"

    def _fake_run(*args: object, **kwargs: object) -> _FakeCompletedProcess:
        return _FakeCompletedProcess()

    monkeypatch.setattr(subprocess, "run", _fake_run)
    assert release._detect_git_sha() == "abc1234"
