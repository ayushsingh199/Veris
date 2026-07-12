"""Tests for MetricDelta, PredictionDelta, and RunComparison validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.regression.results import MetricDelta, PredictionDelta, RunComparison


def test_metric_delta_parses() -> None:
    """A valid MetricDelta parses."""
    delta = MetricDelta(metric_name="accuracy", baseline_value=0.9, candidate_value=0.8, delta=-0.1)

    assert delta.percent_change is None


def test_metric_delta_rejects_blank_name() -> None:
    """A blank metric_name is rejected."""
    with pytest.raises(ValidationError):
        MetricDelta(metric_name="  ", baseline_value=0.9, candidate_value=0.8, delta=-0.1)


def test_prediction_delta_parses() -> None:
    """A valid PredictionDelta parses."""
    delta = PredictionDelta(record_id="rec-1", status="new_failure", candidate_error="boom")

    assert delta.baseline_error is None


def test_prediction_delta_rejects_invalid_status() -> None:
    """A status outside the allowed literal set is rejected."""
    with pytest.raises(ValidationError):
        PredictionDelta.model_validate({"record_id": "rec-1", "status": "not_a_real_status"})


def test_prediction_delta_rejects_blank_record_id() -> None:
    """A blank record_id is rejected."""
    with pytest.raises(ValidationError):
        PredictionDelta(record_id="  ", status="new_failure")


def _comparison_kwargs(**overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "baseline_run_id": "run-1",
        "candidate_run_id": "run-2",
        "task_name": "email_classification",
        "overall_regression_score": 0.0,
    }
    data.update(overrides)
    return data


def test_run_comparison_parses_with_defaults() -> None:
    """A minimal valid RunComparison parses with empty collections by default."""
    comparison = RunComparison.model_validate(_comparison_kwargs())

    assert comparison.metric_deltas == {}
    assert comparison.new_failures == []


@pytest.mark.parametrize("field", ["baseline_run_id", "candidate_run_id", "task_name"])
def test_run_comparison_rejects_blank_text_fields(field: str) -> None:
    """Blank required text fields are rejected."""
    with pytest.raises(ValidationError):
        RunComparison.model_validate(_comparison_kwargs(**{field: "  "}))


@pytest.mark.parametrize("score", [-0.1, 1.1])
def test_run_comparison_rejects_score_out_of_range(score: float) -> None:
    """overall_regression_score outside [0.0, 1.0] is rejected."""
    with pytest.raises(ValidationError):
        RunComparison.model_validate(_comparison_kwargs(overall_regression_score=score))


@pytest.mark.parametrize("score", [0.0, 0.5, 1.0])
def test_run_comparison_accepts_score_boundary_values(score: float) -> None:
    """overall_regression_score exactly at the documented boundaries is accepted."""
    comparison = RunComparison.model_validate(_comparison_kwargs(overall_regression_score=score))

    assert comparison.overall_regression_score == score
