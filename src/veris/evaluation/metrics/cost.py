"""Cost metric: total estimated USD cost across all predictions, task-agnostic."""

from __future__ import annotations

import logging

from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult

_LOGGER = logging.getLogger(__name__)


class CostMetric(Metric):
    """Total estimated USD cost across all predictions, with average per record."""

    name = "cost"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Sum estimated cost across every prediction that reports one.

        Args:
            predictions: Every prediction produced by the run.
            task: The evaluation task being scored (unused by this metric).

        Returns:
            A `MetricResult` whose value is the total estimated cost in USD.
        """
        costs = [p.estimated_cost for p in predictions if p.estimated_cost is not None]
        if not costs:
            _LOGGER.warning("No cost data available for cost metric")
            return MetricResult(metric_name=self.name, value=0.0, details={"count": 0})

        total = sum(costs)
        _LOGGER.info("Total cost: $%.6f over %d predictions", total, len(costs))
        return MetricResult(
            metric_name=self.name,
            value=total,
            details={"average_cost_per_record": total / len(costs), "count": len(costs)},
        )


register_metric("cost", CostMetric)
