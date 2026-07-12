"""Abstract metric interface — the plugin point for evaluation scoring.

Adding a new metric requires only creating one new class implementing
`evaluate()` and registering it; `EvaluationRunner` never changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import MetricResult
from veris.llm.base import LLMClient


class Metric(ABC):
    """A pluggable evaluation metric computed over a run's predictions."""

    name: str

    def __init__(self, *, llm_client: LLMClient) -> None:
        """Initialize the metric.

        Args:
            llm_client: The same LLM client used for predictions in this
                run. Most metrics ignore it; LLM-as-judge metrics use it
                to score outputs.
        """
        self._llm_client = llm_client

    @abstractmethod
    async def evaluate(
        self, predictions: list[PredictionRecord], *, task: EvaluationTask
    ) -> MetricResult:
        """Compute this metric over a completed run's predictions.

        Args:
            predictions: Every prediction produced by the run, including failures.
            task: The evaluation task being scored, for metric configuration.

        Returns:
            A `MetricResult` summarizing this metric's score.
        """
