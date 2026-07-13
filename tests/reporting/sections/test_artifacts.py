"""Tests for `build_artifact_section`."""

from __future__ import annotations

from datetime import UTC, datetime

from veris.evaluation.results import ArtifactManifest
from veris.reporting.sections.artifacts import build_artifact_section


def test_artifact_section_is_none_without_manifest() -> None:
    """No manifest means no artifacts section."""
    assert build_artifact_section(None) is None


def test_artifact_section_lists_files_sorted_by_logical_name() -> None:
    """Files are listed sorted by logical name, regardless of manifest dict order."""
    manifest = ArtifactManifest(
        run_id="run-1",
        artifact_dir="/artifacts/run-1",
        files={"summary": "summary.json", "logs": "logs.txt", "metrics": "metrics.json"},
        created_at=datetime.now(UTC),
    )
    section = build_artifact_section(manifest)

    assert section is not None
    assert section.run_id == "run-1"
    assert section.artifact_dir == "/artifacts/run-1"
    assert [f.logical_name for f in section.files] == ["logs", "metrics", "summary"]
