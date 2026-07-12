"""Tests for EvaluationTask and PredictionRecord validation."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.evaluation.models import EvaluationTask, PredictionRecord


def _task_kwargs(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "task_name": "email_classification",
        "description": "A test evaluation task.",
        "model": "gpt-4o-mini",
        "metrics": ["accuracy"],
    }
    data.update(overrides)
    return data


def test_evaluation_task_parses_with_defaults() -> None:
    """A minimal valid task parses, with provider/prompt/dataset version defaults."""
    task = EvaluationTask.model_validate(_task_kwargs())

    assert task.provider == "mock"
    assert task.prompt_version is None
    assert task.dataset_version is None
    assert task.configuration == {}


@pytest.mark.parametrize("field", ["task_name", "description", "provider", "model"])
def test_evaluation_task_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    with pytest.raises(ValidationError):
        EvaluationTask.model_validate(_task_kwargs(**{field: "   "}))


def test_evaluation_task_rejects_empty_metrics() -> None:
    """An empty metrics list is rejected."""
    with pytest.raises(ValidationError):
        EvaluationTask.model_validate(_task_kwargs(metrics=[]))


def test_evaluation_task_rejects_blank_metric_name() -> None:
    """A blank metric name is rejected."""
    with pytest.raises(ValidationError):
        EvaluationTask.model_validate(_task_kwargs(metrics=["accuracy", "  "]))


def test_evaluation_task_rejects_duplicate_metrics() -> None:
    """Duplicate metric names are rejected."""
    with pytest.raises(ValidationError):
        EvaluationTask.model_validate(_task_kwargs(metrics=["accuracy", "accuracy"]))


def test_evaluation_task_is_immutable() -> None:
    """EvaluationTask instances cannot be mutated after construction."""
    task = EvaluationTask.model_validate(_task_kwargs())

    with pytest.raises(ValidationError):
        task.model = "other-model"  # type: ignore[misc]


def _prediction_kwargs(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "record_id": "rec-1",
        "input": {"text": "hello"},
        "expected_output": {"label": "a"},
        "actual_output": {"label": "a"},
        "timestamp": datetime(2026, 1, 1, tzinfo=UTC),
    }
    data.update(overrides)
    return data


def test_prediction_record_success_case() -> None:
    """A successful prediction (actual_output set, no error) parses."""
    record = PredictionRecord.model_validate(_prediction_kwargs())

    assert record.actual_output == {"label": "a"}
    assert record.error is None


def test_prediction_record_failure_case() -> None:
    """A failed prediction (error set, no actual_output) parses."""
    record = PredictionRecord.model_validate(
        _prediction_kwargs(actual_output=None, error="timed out")
    )

    assert record.actual_output is None
    assert record.error == "timed out"


def test_prediction_record_rejects_both_output_and_error() -> None:
    """A record with both actual_output and error set is rejected."""
    with pytest.raises(ValidationError, match="exactly one"):
        PredictionRecord.model_validate(_prediction_kwargs(error="also failed"))


def test_prediction_record_rejects_neither_output_nor_error() -> None:
    """A record with neither actual_output nor error set is rejected."""
    with pytest.raises(ValidationError, match="exactly one"):
        PredictionRecord.model_validate(_prediction_kwargs(actual_output=None))


def test_prediction_record_rejects_blank_record_id() -> None:
    """A blank record_id is rejected."""
    with pytest.raises(ValidationError):
        PredictionRecord.model_validate(_prediction_kwargs(record_id=""))


def test_prediction_record_rejects_naive_timestamp() -> None:
    """A timezone-naive timestamp is rejected."""
    with pytest.raises(ValidationError):
        PredictionRecord.model_validate(_prediction_kwargs(timestamp=datetime(2026, 1, 1)))


def test_prediction_record_is_immutable() -> None:
    """PredictionRecord instances cannot be mutated after construction."""
    record = PredictionRecord.model_validate(_prediction_kwargs())

    with pytest.raises(ValidationError):
        record.error = "mutated"  # type: ignore[misc]
