"""Tests for `build_timeline_section`."""

from __future__ import annotations

from tests.reporting.conftest import make_history
from veris.reporting.sections.timeline import build_timeline_section


def test_timeline_section_is_none_for_empty_history() -> None:
    """No prior runs means no timeline section."""
    assert build_timeline_section([]) is None


def test_timeline_section_has_one_entry_per_run_with_outcome_badges() -> None:
    """Each run becomes one entry; failed runs get a warning badge, not pass."""
    history = make_history(3)
    section = build_timeline_section(history)

    assert section is not None
    assert len(section.entries) == 3
    # make_history alternates: index 0 is fully successful, index 1 has a failure.
    assert section.entries[0].status_badge.label == "Success"
    assert section.entries[1].status_badge.label == "Had failures"
