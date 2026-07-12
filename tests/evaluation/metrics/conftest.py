"""Shared helpers for metric tests."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from veris.evaluation.models import EvaluationTask, PredictionRecord


def make_task(**overrides: Any) -> EvaluationTask:
    """Build a minimal valid EvaluationTask for metric tests."""
    data: dict[str, Any] = {
        "task_name": "email_classification",
        "description": "test",
        "model": "test-model",
        "metrics": ["accuracy"],
    }
    data.update(overrides)
    return EvaluationTask.model_validate(data)


def make_success(
    record_id: str,
    *,
    expected: dict[str, Any],
    actual: dict[str, Any],
    latency_ms: float | None = 100.0,
    input_tokens: int | None = 10,
    output_tokens: int | None = 5,
    estimated_cost: float | None = 0.001,
) -> PredictionRecord:
    """Build a successful PredictionRecord."""
    total_tokens = None
    if input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens
    return PredictionRecord(
        record_id=record_id,
        input={},
        expected_output=expected,
        actual_output=actual,
        latency_ms=latency_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        estimated_cost=estimated_cost,
        timestamp=datetime.now(UTC),
    )


def make_failure(
    record_id: str, *, expected: dict[str, Any], error: str = "failed"
) -> PredictionRecord:
    """Build a failed PredictionRecord."""
    return PredictionRecord(
        record_id=record_id,
        input={},
        expected_output=expected,
        error=error,
        timestamp=datetime.now(UTC),
    )
