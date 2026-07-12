"""Tests for CostMetric."""

from __future__ import annotations

import pytest

from tests.evaluation.conftest import ScriptedLLMClient
from tests.evaluation.metrics.conftest import make_success, make_task
from veris.evaluation.metrics.cost import CostMetric


def _metric() -> CostMetric:
    return CostMetric(llm_client=ScriptedLLMClient([]))


async def test_total_and_average_cost() -> None:
    """The metric value is total cost; details include the average per record."""
    predictions = [
        make_success("r1", expected={}, actual={}, estimated_cost=0.001),
        make_success("r2", expected={}, actual={}, estimated_cost=0.003),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == pytest.approx(0.004)
    assert result.details["average_cost_per_record"] == pytest.approx(0.002)
    assert result.details["count"] == 2


async def test_predictions_without_cost_are_ignored() -> None:
    """A prediction with estimated_cost=None is excluded from totals."""
    predictions = [
        make_success("r1", expected={}, actual={}, estimated_cost=0.001),
        make_success("r2", expected={}, actual={}, estimated_cost=None),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.details["count"] == 1


async def test_no_cost_data_scores_zero() -> None:
    """No cost data at all produces a 0.0 score with count 0."""
    predictions = [make_success("r1", expected={}, actual={}, estimated_cost=None)]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.0
    assert result.details == {"count": 0}
