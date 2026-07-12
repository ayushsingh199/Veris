"""Token usage metric: total and average tokens consumed, task-agnostic."""

from __future__ import annotations

import logging

from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult

_LOGGER = logging.getLogger(__name__)


class TokenUsageMetric(Metric):
    """Total tokens consumed across all predictions, with input/output/average detail."""

    name = "token_usage"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Sum total/input/output tokens across every prediction that reports usage.

        Args:
            predictions: Every prediction produced by the run.
            task: The evaluation task being scored (unused by this metric).

        Returns:
            A `MetricResult` whose value is the total token count.
        """
        totals = [p.total_tokens for p in predictions if p.total_tokens is not None]
        input_tokens = [p.input_tokens for p in predictions if p.input_tokens is not None]
        output_tokens = [p.output_tokens for p in predictions if p.output_tokens is not None]

        if not totals:
            _LOGGER.warning("No token usage data available for token_usage metric")
            return MetricResult(metric_name=self.name, value=0.0, details={"count": 0})

        total = sum(totals)
        _LOGGER.info("Total tokens: %d over %d predictions", total, len(totals))
        return MetricResult(
            metric_name=self.name,
            value=float(total),
            details={
                "total_input_tokens": sum(input_tokens),
                "total_output_tokens": sum(output_tokens),
                "average_total_tokens": total / len(totals),
                "count": len(totals),
            },
        )


register_metric("token_usage", TokenUsageMetric)
