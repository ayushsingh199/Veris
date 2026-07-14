"""Release metadata: application version, git SHA, build timestamp, schema version.

`git_sha`/`build_timestamp` are normally baked into the Docker image at
build time (Part B passes them as `ARG`s and sets `VERIS_GIT_SHA`/
`VERIS_BUILD_TIMESTAMP` environment variables); when running from a
source checkout with neither set, the git SHA is best-effort detected
from the local repository so `veris version`/`veris doctor` remain useful
outside a container.
"""

from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path

from pydantic import BaseModel, ConfigDict

import veris

_LOGGER = logging.getLogger(__name__)

SCHEMA_VERSION = 1
"""Bumped whenever `veris.storage.orm` changes the persisted table shape."""

MIGRATION_VERSION = 1
"""Bumped whenever `veris migrate` must apply a new schema change."""

_GIT_SHA_ENV_VAR = "VERIS_GIT_SHA"
_BUILD_TIMESTAMP_ENV_VAR = "VERIS_BUILD_TIMESTAMP"
_GIT_COMMAND_TIMEOUT_SECONDS = 2.0


class ReleaseInfo(BaseModel):
    """Everything needed to answer "what exactly is running right now"."""

    model_config = ConfigDict(frozen=True)

    version: str
    git_sha: str | None
    build_timestamp: str | None
    schema_version: int
    migration_version: int


def get_release_info() -> ReleaseInfo:
    """Assemble the current process's release metadata.

    Returns:
        A `ReleaseInfo` combining the package version, git SHA, build
        timestamp, schema version, and migration version.
    """
    return ReleaseInfo(
        version=veris.__version__,
        git_sha=os.environ.get(_GIT_SHA_ENV_VAR) or _detect_git_sha(),
        build_timestamp=os.environ.get(_BUILD_TIMESTAMP_ENV_VAR),
        schema_version=SCHEMA_VERSION,
        migration_version=MIGRATION_VERSION,
    )


def _detect_git_sha() -> str | None:
    """Best-effort detect the current commit SHA from a local git checkout.

    Returns:
        The short commit SHA, or None if git is unavailable, this isn't a
        git checkout, or the command times out.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=_GIT_COMMAND_TIMEOUT_SECONDS,
            check=True,
        )
    except (
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        FileNotFoundError,
        OSError,
    ) as exc:
        _LOGGER.debug("Could not detect git SHA: %s", exc)
        return None
    return result.stdout.strip() or None
