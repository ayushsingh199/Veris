"""Built-in evaluation metrics, self-registered into `metrics.registry` on import.

Adding a new metric means adding a module here and importing it below —
`registry.py` and `EvaluationRunner` never change.
"""

from __future__ import annotations

from veris.evaluation.metrics import (
    accuracy,
    category_accuracy,
    cost,
    latency,
    summary_judge,
    token_usage,
)
from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import get_metric_class, list_metrics, register_metric

__all__ = [
    "Metric",
    "accuracy",
    "category_accuracy",
    "cost",
    "get_metric_class",
    "latency",
    "list_metrics",
    "register_metric",
    "summary_judge",
    "token_usage",
]
