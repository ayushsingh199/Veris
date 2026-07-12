"""Latency metric: average, min, max, and p95 request latency, task-agnostic."""

from __future__ import annotations

import logging

from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult

_LOGGER = logging.getLogger(__name__)


class LatencyMetric(Metric):
    """Average request latency in milliseconds, with min/max/p95 in details."""

    name = "latency"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Compute average latency across every prediction that reports one.

        Args:
            predictions: Every prediction produced by the run.
            task: The evaluation task being scored (unused by this metric).

        Returns:
            A `MetricResult` whose value is the average latency in milliseconds.
        """
        latencies = sorted(p.latency_ms for p in predictions if p.latency_ms is not None)
        if not latencies:
            _LOGGER.warning("No latency data available for latency metric")
            return MetricResult(metric_name=self.name, value=0.0, details={"count": 0})

        average = sum(latencies) / len(latencies)
        p95_index = min(len(latencies) - 1, int(len(latencies) * 0.95))
        _LOGGER.info("Average latency: %.1fms over %d predictions", average, len(latencies))
        return MetricResult(
            metric_name=self.name,
            value=average,
            details={
                "min_ms": latencies[0],
                "max_ms": latencies[-1],
                "p95_ms": latencies[p95_index],
                "count": len(latencies),
            },
        )


register_metric("latency", LatencyMetric)
