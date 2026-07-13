"""Run metadata section: identity and provenance details for the reported run."""

from __future__ import annotations

import logging

from veris.evaluation.results import EvaluationResult
from veris.regression.models import RunMetadata
from veris.reporting.formatting import format_datetime, format_duration
from veris.reporting.view_models.sections import RunMetadataSection

_LOGGER = logging.getLogger(__name__)


def build_run_metadata_section(
    result: EvaluationResult, run_metadata: RunMetadata | None
) -> RunMetadataSection:
    """Build the report's run metadata section.

    Args:
        result: The evaluation run being reported on.
        run_metadata: Lightweight metadata for this run, if available from a store
            (used only for its `labels`; everything else comes from `result`).

    Returns:
        The populated `RunMetadataSection`.
    """
    task = result.task
    summary = result.summary
    tags = run_metadata.labels if run_metadata is not None else []
    _LOGGER.debug("Built run metadata section: run_id=%s tags=%s", result.run_id, tags)
    return RunMetadataSection(
        run_id=result.run_id,
        task_name=task.task_name,
        model=task.model,
        provider=task.provider,
        prompt_version=task.prompt_version,
        dataset_version=task.dataset_version,
        tags=tags,
        started_at_display=format_datetime(summary.started_at),
        completed_at_display=format_datetime(summary.completed_at),
        duration_display=format_duration(summary.duration_seconds),
    )
