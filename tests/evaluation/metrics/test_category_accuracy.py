"""Tests for CategoryAccuracyMetric."""

from __future__ import annotations

from tests.evaluation.conftest import ScriptedLLMClient
from tests.evaluation.metrics.conftest import make_failure, make_success, make_task
from veris.evaluation.metrics.category_accuracy import CategoryAccuracyMetric


def _metric() -> CategoryAccuracyMetric:
    return CategoryAccuracyMetric(llm_client=ScriptedLLMClient([]))


async def test_ignores_non_category_fields() -> None:
    """A mismatched summary doesn't hurt the score as long as category matches."""
    predictions = [
        make_success(
            "r1",
            expected={"category": "billing", "summary": "expected text"},
            actual={"category": "billing", "summary": "completely different text"},
        ),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 1.0


async def test_wrong_category_scores_incorrect() -> None:
    """A mismatched category counts against the score even if summary matches."""
    predictions = [
        make_success(
            "r1",
            expected={"category": "billing", "summary": "same text"},
            actual={"category": "technical", "summary": "same text"},
        ),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.0


async def test_per_category_breakdown() -> None:
    """The details include correct/total counts broken down by expected category."""
    predictions = [
        make_success("r1", expected={"category": "billing"}, actual={"category": "billing"}),
        make_success("r2", expected={"category": "billing"}, actual={"category": "technical"}),
        make_success("r3", expected={"category": "technical"}, actual={"category": "technical"}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.details["per_category"]["billing"] == {"correct": 1, "total": 2}
    assert result.details["per_category"]["technical"] == {"correct": 1, "total": 1}


async def test_records_without_category_field_are_excluded() -> None:
    """Predictions whose expected_output has no 'category' key are ignored."""
    predictions = [
        make_success("r1", expected={"summary": "no category here"}, actual={"summary": "x"}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.0
    assert result.details == {"evaluable_count": 0}


async def test_failed_predictions_are_excluded() -> None:
    """Failed predictions don't count toward the denominator."""
    predictions = [
        make_success("r1", expected={"category": "billing"}, actual={"category": "billing"}),
        make_failure("r2", expected={"category": "billing"}),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.details["evaluable_count"] == 1
