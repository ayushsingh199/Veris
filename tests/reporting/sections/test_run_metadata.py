"""Tests for `build_run_metadata_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_history, make_result
from veris.reporting.sections.run_metadata import build_run_metadata_section


def test_run_metadata_section_without_run_metadata_has_no_tags() -> None:
    """Without a RunMetadata input, tags default to an empty list."""
    result = make_result("run-1")
    section = build_run_metadata_section(result, None)

    assert section.run_id == "run-1"
    assert section.task_name == "email_classification"
    assert section.tags == []


def test_run_metadata_section_uses_labels_from_run_metadata() -> None:
    """When RunMetadata is supplied, its labels become the section's tags."""
    result = make_result("run-0")
    history = make_history(1)
    tagged = history[0].model_copy(update={"labels": ["baseline", "production"]})

    section = build_run_metadata_section(result, tagged)
    assert section.tags == ["baseline", "production"]
