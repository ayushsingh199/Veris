"""Timeline section: a chronological table of prior runs for the same task."""

from __future__ import annotations

import logging

from veris.regression.models import RunMetadata
from veris.reporting.formatting import format_datetime, format_duration
from veris.reporting.view_models.badges import Badge
from veris.reporting.view_models.sections import TimelineEntryVM, TimelineSection

_LOGGER = logging.getLogger(__name__)


def build_timeline_section(history: list[RunMetadata]) -> TimelineSection | None:
    """Build the report's timeline section.

    Args:
        history: Prior runs for the same task, oldest to newest.

    Returns:
        The populated `TimelineSection`, or None if no history was supplied.
    """
    if not history:
        _LOGGER.debug("No run history supplied; skipping timeline section")
        return None

    entries = [_build_entry(run) for run in history]
    _LOGGER.debug("Built timeline section: entries=%d", len(entries))
    return TimelineSection(entries=entries)


def _build_entry(run: RunMetadata) -> TimelineEntryVM:
    """Build one timeline row from a run's metadata.

    Args:
        run: The run to summarize.

    Returns:
        The populated `TimelineEntryVM`.
    """
    duration = (run.completed_at - run.started_at).total_seconds()
    status_badge = (
        Badge(label="Success", variant="pass")
        if run.is_fully_successful
        else Badge(label="Had failures", variant="warning")
    )
    return TimelineEntryVM(
        run_id=run.run_id,
        started_at_display=format_datetime(run.started_at),
        duration_display=format_duration(duration),
        status_badge=status_badge,
    )
