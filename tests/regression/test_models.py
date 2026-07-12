"""Tests for RunMetadata, RunHistory, and BaselineReference validation."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.regression.models import BaselineReference, RunHistory, RunMetadata


def _metadata_kwargs(**overrides: object) -> dict[str, object]:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    data: dict[str, object] = {
        "run_id": "run-1",
        "task_name": "email_classification",
        "model": "gpt-4o-mini",
        "provider": "mock",
        "started_at": now,
        "completed_at": now,
        "total_records": 10,
        "successful_predictions": 9,
        "failed_predictions": 1,
        "artifact_dir": "artifacts/run-1",
    }
    data.update(overrides)
    return data


def test_run_metadata_parses_with_defaults() -> None:
    """A minimal valid RunMetadata parses, with metric_values/labels defaulting to empty."""
    metadata = RunMetadata.model_validate(_metadata_kwargs())

    assert metadata.metric_values == {}
    assert metadata.labels == []
    assert metadata.prompt_version is None


@pytest.mark.parametrize("field", ["run_id", "task_name", "model", "provider", "artifact_dir"])
def test_run_metadata_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    with pytest.raises(ValidationError):
        RunMetadata.model_validate(_metadata_kwargs(**{field: "  "}))


@pytest.mark.parametrize("field", ["total_records", "successful_predictions", "failed_predictions"])
def test_run_metadata_rejects_negative_counts(field: str) -> None:
    """Negative counts are rejected."""
    with pytest.raises(ValidationError):
        RunMetadata.model_validate(_metadata_kwargs(**{field: -1}))


def test_is_fully_successful_true_when_no_failures() -> None:
    """is_fully_successful is True when failed_predictions is 0 and records were processed."""
    metadata = RunMetadata.model_validate(_metadata_kwargs(failed_predictions=0))

    assert metadata.is_fully_successful is True


def test_is_fully_successful_false_when_failures_exist() -> None:
    """is_fully_successful is False when there are any failures."""
    metadata = RunMetadata.model_validate(_metadata_kwargs(failed_predictions=1))

    assert metadata.is_fully_successful is False


def test_is_fully_successful_false_when_no_records_processed() -> None:
    """is_fully_successful is False for an empty run, even with zero failures."""
    metadata = RunMetadata.model_validate(
        _metadata_kwargs(total_records=0, successful_predictions=0, failed_predictions=0)
    )

    assert metadata.is_fully_successful is False


def test_run_metadata_is_immutable() -> None:
    """RunMetadata instances cannot be mutated after construction."""
    metadata = RunMetadata.model_validate(_metadata_kwargs())

    with pytest.raises(ValidationError):
        metadata.run_id = "other"  # type: ignore[misc]


def test_run_history_len_reflects_run_count() -> None:
    """RunHistory.__len__ returns the number of runs."""
    metadata = RunMetadata.model_validate(_metadata_kwargs())
    history = RunHistory(task_name="email_classification", runs=[metadata])

    assert len(history) == 1


def test_run_history_defaults_to_empty_runs() -> None:
    """RunHistory.runs defaults to an empty list."""
    history = RunHistory(task_name="email_classification")

    assert len(history) == 0


def test_run_history_rejects_blank_task_name() -> None:
    """A blank task_name is rejected."""
    with pytest.raises(ValidationError):
        RunHistory(task_name="  ")


def test_baseline_reference_parses() -> None:
    """A valid BaselineReference parses with default empty details."""
    reference = BaselineReference(
        strategy_name="previous_run",
        resolved_run_id="run-1",
        resolved_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    assert reference.details == {}


@pytest.mark.parametrize("field", ["strategy_name", "resolved_run_id"])
def test_baseline_reference_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    kwargs = {
        "strategy_name": "previous_run",
        "resolved_run_id": "run-1",
        "resolved_at": datetime(2026, 1, 1, tzinfo=UTC),
    }
    kwargs[field] = "  "
    with pytest.raises(ValidationError):
        BaselineReference.model_validate(kwargs)
