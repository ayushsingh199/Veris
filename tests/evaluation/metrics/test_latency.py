"""Tests for LatencyMetric."""

from __future__ import annotations

from tests.evaluation.conftest import ScriptedLLMClient
from tests.evaluation.metrics.conftest import make_success, make_task
from veris.evaluation.metrics.latency import LatencyMetric


def _metric() -> LatencyMetric:
    return LatencyMetric(llm_client=ScriptedLLMClient([]))


async def test_average_latency_across_predictions() -> None:
    """The metric value is the average latency in milliseconds."""
    predictions = [
        make_success("r1", expected={}, actual={}, latency_ms=100.0),
        make_success("r2", expected={}, actual={}, latency_ms=200.0),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 150.0
    assert result.details["min_ms"] == 100.0
    assert result.details["max_ms"] == 200.0
    assert result.details["count"] == 2


async def test_p95_is_within_the_observed_range() -> None:
    """p95 latency falls within [min, max] of the observed latencies."""
    predictions = [
        make_success(f"r{i}", expected={}, actual={}, latency_ms=float(i * 10))
        for i in range(1, 11)
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.details["min_ms"] <= result.details["p95_ms"] <= result.details["max_ms"]


async def test_predictions_without_latency_are_ignored() -> None:
    """A prediction with latency_ms=None is excluded from the average."""
    predictions = [
        make_success("r1", expected={}, actual={}, latency_ms=100.0),
        make_success("r2", expected={}, actual={}, latency_ms=None),
    ]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 100.0
    assert result.details["count"] == 1


async def test_no_latency_data_scores_zero() -> None:
    """No latency data at all produces a 0.0 score with count 0."""
    predictions = [make_success("r1", expected={}, actual={}, latency_ms=None)]

    result = await _metric().evaluate(predictions, task=make_task())

    assert result.value == 0.0
    assert result.details == {"count": 0}
