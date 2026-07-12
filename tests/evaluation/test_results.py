"""Tests for MetricResult, EvaluationSummary, EvaluationResult, and ArtifactManifest."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import (
    ArtifactManifest,
    EvaluationResult,
    EvaluationSummary,
    MetricResult,
)


def test_metric_result_parses() -> None:
    """A valid metric result parses with default empty details."""
    result = MetricResult(metric_name="accuracy", value=0.75)

    assert result.details == {}


def test_metric_result_rejects_blank_name() -> None:
    """A blank metric_name is rejected."""
    with pytest.raises(ValidationError):
        MetricResult(metric_name="  ", value=0.5)


def _summary_kwargs(**overrides: object) -> dict[str, object]:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    data: dict[str, object] = {
        "run_id": "run-1",
        "task_name": "email_classification",
        "total_records": 10,
        "successful_predictions": 9,
        "failed_predictions": 1,
        "metrics": [MetricResult(metric_name="accuracy", value=0.9)],
        "started_at": now,
        "completed_at": now,
        "duration_seconds": 12.5,
    }
    data.update(overrides)
    return data


def test_evaluation_summary_parses() -> None:
    """A valid summary parses."""
    summary = EvaluationSummary.model_validate(_summary_kwargs())

    assert summary.total_records == 10


@pytest.mark.parametrize("field", ["total_records", "successful_predictions", "failed_predictions"])
def test_evaluation_summary_rejects_negative_counts(field: str) -> None:
    """Negative counts are rejected."""
    with pytest.raises(ValidationError):
        EvaluationSummary.model_validate(_summary_kwargs(**{field: -1}))


def test_evaluation_summary_rejects_negative_duration() -> None:
    """A negative duration is rejected."""
    with pytest.raises(ValidationError):
        EvaluationSummary.model_validate(_summary_kwargs(duration_seconds=-1.0))


def test_evaluation_result_bundles_task_predictions_and_summary() -> None:
    """EvaluationResult holds the task, predictions, and summary together."""
    task = EvaluationTask(
        task_name="email_classification", description="d", model="m", metrics=["accuracy"]
    )
    prediction = PredictionRecord(
        record_id="rec-1",
        input={},
        expected_output={"label": "a"},
        actual_output={"label": "a"},
        timestamp=datetime(2026, 1, 1, tzinfo=UTC),
    )
    summary = EvaluationSummary.model_validate(_summary_kwargs())

    result = EvaluationResult(run_id="run-1", task=task, predictions=[prediction], summary=summary)

    assert result.predictions == [prediction]
    assert result.log_lines == []


def test_artifact_manifest_parses() -> None:
    """A valid artifact manifest parses."""
    manifest = ArtifactManifest(
        run_id="run-1",
        artifact_dir="artifacts/run-1",
        files={"predictions": "predictions.json"},
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    assert manifest.files["predictions"] == "predictions.json"
