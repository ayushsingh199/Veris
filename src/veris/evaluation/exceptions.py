"""Typed exceptions for the generic evaluation engine."""

from __future__ import annotations


class EvaluationError(Exception):
    """Base class for all evaluation engine errors."""


class TaskNotRegisteredError(EvaluationError):
    """Raised when an `EvaluationTask.task_name` has no registered `TaskHandler`."""


class MetricNotRegisteredError(EvaluationError):
    """Raised when a metric name in `EvaluationTask.metrics` has no registered `Metric`."""


class ArtifactNotFoundError(EvaluationError):
    """Raised when no artifacts exist for a requested run id."""
