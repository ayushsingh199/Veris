"""Tests for AccuracyMetric: generic exact-match accuracy."""

from __future__ import annotations

from tests.evaluation.conftest import ScriptedLLMClient
from tests.evaluation.metrics.conftest import make_failure, make_success, make_task
from veris.evaluation.metrics.accuracy import AccuracyMetric


def _metric() -> AccuracyMetric:
    return AccuracyMetric(llm_client=ScriptedLLMClient([]))


async def test_all_correct_scores_one() -> None:
    """When every field matches, accuracy is 1.0."""
    predictions = [
        make_success("r1", expected={"label": "a"}, actual={"label": "a"}),
        make_success("r2", expected={"label": "b"}, actual={"label": "b"}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 1.0
    assert result.details == {"correct": 2, "evaluable_count": 2}


async def test_partial_match_scores_between_zero_and_one() -> None:
    """A mix of correct and incorrect predictions produces a fractional score."""
    predictions = [
        make_success("r1", expected={"label": "a"}, actual={"label": "a"}),
        make_success("r2", expected={"label": "b"}, actual={"label": "c"}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.5


async def test_extra_fields_in_actual_output_do_not_hurt_score() -> None:
    """Actual output may contain extra fields beyond what's expected."""
    predictions = [
        make_success("r1", expected={"label": "a"}, actual={"label": "a", "confidence": 0.9}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 1.0


async def test_failed_predictions_are_excluded_from_denominator() -> None:
    """Failed predictions (error set) don't count toward the accuracy denominator."""
    predictions = [
        make_success("r1", expected={"label": "a"}, actual={"label": "a"}),
        make_failure("r2", expected={"label": "b"}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 1.0
    assert result.details["evaluable_count"] == 1


async def test_no_evaluable_predictions_scores_zero() -> None:
    """A run with only failures scores 0.0, not an error."""
    predictions = [make_failure("r1", expected={"label": "a"})]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.0
    assert result.details == {"evaluable_count": 0}


async def test_empty_predictions_scores_zero() -> None:
    """An empty predictions list scores 0.0."""
    result = await _metric().evaluate([], task=make_task())

    assert result.value == 0.0
