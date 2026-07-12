"""Category-accuracy metric.

Specific to classification-style tasks whose `expected_output`/`actual_output`
include a `'category'` field — unlike `AccuracyMetric`, it ignores every
other field (e.g. free-text summaries that won't match verbatim).
"""

from __future__ import annotations

import logging
from collections import defaultdict

from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult

_LOGGER = logging.getLogger(__name__)


class CategoryAccuracyMetric(Metric):
    """Accuracy computed only on the 'category' field, with a per-category breakdown."""

    name = "category_accuracy"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Compute category-only accuracy, with correct/total counts per category.

        Args:
            predictions: Every prediction produced by the run.
            task: The evaluation task being scored (unused by this metric).

        Returns:
            A `MetricResult` whose value is the category match rate in `[0.0, 1.0]`.
        """
        evaluable = [
            p
            for p in predictions
            if p.actual_output is not None and "category" in p.expected_output
        ]
        if not evaluable:
            _LOGGER.warning(
                "No category-bearing predictions available for category_accuracy metric"
            )
            return MetricResult(metric_name=self.name, value=0.0, details={"evaluable_count": 0})

        per_category: dict[str, dict[str, int]] = defaultdict(lambda: {"correct": 0, "total": 0})
        correct = 0
        for prediction in evaluable:
            expected_category = prediction.expected_output.get("category")
            actual_category = (
                prediction.actual_output.get("category") if prediction.actual_output else None
            )
            bucket = per_category[str(expected_category)]
            bucket["total"] += 1
            if actual_category == expected_category:
                bucket["correct"] += 1
                correct += 1

        value = correct / len(evaluable)
        _LOGGER.info("Category accuracy: %.4f (%d/%d)", value, correct, len(evaluable))
        return MetricResult(
            metric_name=self.name,
            value=value,
            details={
                "correct": correct,
                "evaluable_count": len(evaluable),
                "per_category": dict(per_category),
            },
        )


register_metric("category_accuracy", CategoryAccuracyMetric)
