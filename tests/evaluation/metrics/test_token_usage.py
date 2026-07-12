"""Tests for TokenUsageMetric."""

from __future__ import annotations

from tests.evaluation.conftest import ScriptedLLMClient
from tests.evaluation.metrics.conftest import make_success, make_task
from veris.evaluation.metrics.token_usage import TokenUsageMetric


def _metric() -> TokenUsageMetric:
    return TokenUsageMetric(llm_client=ScriptedLLMClient([]))


async def test_totals_and_average_across_predictions() -> None:
    """The metric value is total tokens; details break down input/output/average."""
    predictions = [
        make_success("r1", expected={}, actual={}, input_tokens=10, output_tokens=5),
        make_success("r2", expected={}, actual={}, input_tokens=20, output_tokens=10),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 45.0
    assert result.details["total_input_tokens"] == 30
    assert result.details["total_output_tokens"] == 15
    assert result.details["average_total_tokens"] == 22.5


async def test_predictions_without_tokens_are_ignored() -> None:
    """A prediction with total_tokens=None is excluded from totals."""
    predictions = [
        make_success("r1", expected={}, actual={}, input_tokens=10, output_tokens=5),
        make_success("r2", expected={}, actual={}, input_tokens=None, output_tokens=None),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.details["count"] == 1


async def test_no_token_data_scores_zero() -> None:
    """No token data at all produces a 0.0 score with count 0."""
    predictions = [
        make_success("r1", expected={}, actual={}, input_tokens=None, output_tokens=None)
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.0
    assert result.details == {"count": 0}
