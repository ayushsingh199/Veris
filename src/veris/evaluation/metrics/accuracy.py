"""Generic exact-match accuracy metric — task-agnostic.

Works for any task whose `expected_output` fields should appear verbatim
in `actual_output` (e.g. SQL generation, classification labels). For
classification-style tasks that only need one field to match, see
`CategoryAccuracyMetric` instead.
"""

from __future__ import annotations

import logging
from typing import Any

from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult

_LOGGER = logging.getLogger(__name__)


def _matches(actual: dict[str, Any], expected: dict[str, Any]) -> bool:
    """Return True if every expected field is present and equal in `actual`.

    Args:
        actual: A prediction's `actual_output`.
        expected: A prediction's `expected_output`.

    Returns:
        Whether `actual` matches `expected` on every expected key.
    """
    return all(actual.get(key) == value for key, value in expected.items())


class AccuracyMetric(Metric):
    """Fraction of successful predictions whose output exactly matches every expected field."""

    name = "accuracy"

    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Compute exact-match accuracy over predictions with a non-null actual_output.

        Args:
            predictions: Every prediction produced by the run.
            task: The evaluation task being scored (unused by this metric).

        Returns:
            A `MetricResult` whose value is the exact-match rate in `[0.0, 1.0]`.
        """
        evaluable = [p for p in predictions if p.actual_output is not None]
        if not evaluable:
            _LOGGER.warning("No successful predictions available for accuracy metric")
            return MetricResult(metric_name=self.name, value=0.0, details={"evaluable_count": 0})

        correct = sum(
            1
            for p in evaluable
            if p.actual_output is not None and _matches(p.actual_output, p.expected_output)
        )
        value = correct / len(evaluable)
        _LOGGER.info("Accuracy: %.4f (%d/%d)", value, correct, len(evaluable))
        return MetricResult(
            metric_name=self.name,
            value=value,
            details={"correct": correct, "evaluable_count": len(evaluable)},
        )


register_metric("accuracy", AccuracyMetric)
