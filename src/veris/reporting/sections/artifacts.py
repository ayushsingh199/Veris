"""Artifacts section: where a run's raw artifacts are stored, and what files exist."""

from __future__ import annotations

import logging

from veris.evaluation.results import ArtifactManifest
from veris.reporting.formatting import format_datetime
from veris.reporting.view_models.sections import ArtifactFileVM, ArtifactSection

_LOGGER = logging.getLogger(__name__)


def build_artifact_section(manifest: ArtifactManifest | None) -> ArtifactSection | None:
    """Build the report's artifacts section.

    Args:
        manifest: The run's artifact manifest, if known.

    Returns:
        The populated `ArtifactSection`, or None if no manifest was supplied.
    """
    if manifest is None:
        _LOGGER.debug("No artifact manifest supplied; skipping artifacts section")
        return None

    files = [
        ArtifactFileVM(logical_name=name, filename=filename)
        for name, filename in sorted(manifest.files.items())
    ]
    _LOGGER.debug("Built artifacts section: run_id=%s files=%d", manifest.run_id, len(files))
    return ArtifactSection(
        run_id=manifest.run_id,
        artifact_dir=manifest.artifact_dir,
        files=files,
        created_at_display=format_datetime(manifest.created_at),
    )
