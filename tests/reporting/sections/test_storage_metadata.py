"""Tests for `build_storage_metadata_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_history
from veris.reporting.sections.storage_metadata import build_storage_metadata_section


def test_storage_metadata_section_is_none_without_run_metadata() -> None:
    """No RunMetadata means no storage metadata section."""
    assert build_storage_metadata_section(None) is None


def test_storage_metadata_section_is_none_when_schema_version_unset() -> None:
    """A filesystem-backed RunMetadata (schema_version=None) yields no section."""
    metadata = make_history(1)[0].model_copy(update={"schema_version": None})
    assert build_storage_metadata_section(metadata) is None


def test_storage_metadata_section_populates_from_sqlite_backed_metadata() -> None:
    """A SQLite-backed RunMetadata (schema_version set) produces a full section."""
    metadata = make_history(1)[0]
    section = build_storage_metadata_section(metadata)

    assert section is not None
    assert section.backend == "sqlite"
    assert section.schema_version == 1
    assert section.migration_version == 1
