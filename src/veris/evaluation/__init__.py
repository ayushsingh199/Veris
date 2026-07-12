"""Generic, task-agnostic evaluation engine.

Nothing in `EvaluationRunner`, `Metric`, or the result models is specific
to email classification — task-specific behavior lives entirely behind the
`TaskHandler` port (see `veris.evaluation.task_handler`).
"""

from __future__ import annotations

from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.exceptions import (
    ArtifactNotFoundError,
    EvaluationError,
    MetricNotRegisteredError,
    TaskNotRegisteredError,
)
from veris.evaluation.execution import PredictionExecutor
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import get_metric_class, list_metrics
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.repository import EvaluationRepository, RunRepository
from veris.evaluation.results import (
    ArtifactManifest,
    EvaluationResult,
    EvaluationSummary,
    MetricResult,
)
from veris.evaluation.runner import EvaluationRunner
from veris.evaluation.task_handler import TaskHandler
from veris.evaluation.task_registry import get_task_handler, list_task_handlers

__all__ = [
    "ArtifactManifest",
    "ArtifactNotFoundError",
    "ArtifactRepository",
    "EvaluationError",
    "EvaluationRepository",
    "EvaluationResult",
    "EvaluationRunner",
    "EvaluationSummary",
    "EvaluationTask",
    "FileSystemArtifactRepository",
    "Metric",
    "MetricNotRegisteredError",
    "MetricResult",
    "PredictionExecutor",
    "PredictionRecord",
    "RunRepository",
    "TaskHandler",
    "TaskNotRegisteredError",
    "get_metric_class",
    "get_task_handler",
    "list_metrics",
    "list_task_handlers",
]
