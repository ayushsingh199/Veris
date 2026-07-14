"""Runtime diagnostics: environment and dependency checks backing `veris doctor`.

Every check follows `HealthService.check_readiness`'s rule (Phase 11): a
failed check is reported, never raised, so one broken dependency doesn't
stop the rest of the diagnostic sweep from running.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass

from veris.cache import create_default_cache
from veris.config import get_settings
from veris.storage import create_default_run_store

_LOGGER = logging.getLogger(__name__)

_MINIMUM_PYTHON_VERSION = (3, 11)
_CACHE_PING_KEY = "diagnostics:ping"
_CACHE_PING_VALUE = "pong"


@dataclass(frozen=True)
class DiagnosticCheck:
    """The outcome of one runtime diagnostic check."""

    name: str
    healthy: bool
    detail: str


def run_diagnostics() -> list[DiagnosticCheck]:
    """Run every runtime diagnostic check.

    Returns:
        One `DiagnosticCheck` per check performed: Python version,
        application settings, storage, and cache.
    """
    return [_check_python_version(), _check_settings(), _check_storage(), _check_cache()]


def _check_python_version() -> DiagnosticCheck:
    """Check the running interpreter meets Veris's minimum Python version.

    Returns:
        A `DiagnosticCheck` for `'python_version'`.
    """
    version = sys.version_info
    healthy = (version.major, version.minor) >= _MINIMUM_PYTHON_VERSION
    return DiagnosticCheck(
        name="python_version",
        healthy=healthy,
        detail=f"{version.major}.{version.minor}.{version.micro}",
    )


def _check_settings() -> DiagnosticCheck:
    """Check that application settings load without validation errors.

    Returns:
        A `DiagnosticCheck` for `'settings'`.
    """
    try:
        settings = get_settings()
    except Exception as exc:
        _LOGGER.warning("Diagnostic check failed: settings error=%s", exc)
        return DiagnosticCheck(name="settings", healthy=False, detail=str(exc))
    return DiagnosticCheck(
        name="settings", healthy=True, detail=f"environment={settings.environment}"
    )


def _check_storage() -> DiagnosticCheck:
    """Check that the default `RunStore` is reachable and its schema is ready.

    Returns:
        A `DiagnosticCheck` for `'storage'`.
    """
    try:
        create_default_run_store()
    except Exception as exc:
        _LOGGER.warning("Diagnostic check failed: storage error=%s", exc)
        return DiagnosticCheck(name="storage", healthy=False, detail=str(exc))
    return DiagnosticCheck(name="storage", healthy=True, detail="schema ready")


def _check_cache() -> DiagnosticCheck:
    """Check that the default `Cache` can round-trip a value.

    Returns:
        A `DiagnosticCheck` for `'cache'`.
    """
    try:
        cache = create_default_cache()
        cache.set(_CACHE_PING_KEY, _CACHE_PING_VALUE)
        roundtripped = cache.get(_CACHE_PING_KEY) == _CACHE_PING_VALUE
        cache.delete(_CACHE_PING_KEY)
    except Exception as exc:
        _LOGGER.warning("Diagnostic check failed: cache error=%s", exc)
        return DiagnosticCheck(name="cache", healthy=False, detail=str(exc))
    detail = "ok" if roundtripped else "cache did not round-trip a value"
    return DiagnosticCheck(name="cache", healthy=roundtripped, detail=detail)
