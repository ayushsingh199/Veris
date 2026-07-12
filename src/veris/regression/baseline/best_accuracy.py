"""Baseline strategy: the historical run with the best value for a given metric.

Named "BestAccuracy" per spec, but configurable to any metric — defaults
to 'accuracy' since that's the common case, not because it's hardcoded.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.regression.baseline.base import BaselineStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.models import BaselineReference
from veris.regression.repository import RunHistoryRepository

_LOGGER = logging.getLogger(__name__)


class BestAccuracyStrategy(BaselineStrategy):
    """Uses the run (excluding the candidate) with the highest value for a metric."""

    name = "best_accuracy"

    def __init__(
        self, history_repository: RunHistoryRepository, metric_name: str = "accuracy"
    ) -> None:
        """Initialize the strategy.

        Args:
            history_repository: The run history to search.
            metric_name: Which metric to maximize. Defaults to 'accuracy'.
        """
        self._history_repository = history_repository
        self._metric_name = metric_name

    def resolve(self, *, task_name: str, candidate_run_id: str) -> BaselineReference:
        """Resolve the run with the highest value for this strategy's metric.

        Args:
            task_name: The task both runs belong to.
            candidate_run_id: The run id being evaluated against a baseline.

        Returns:
            A `BaselineReference` for the best-scoring run.

        Raises:
            BaselineNotFoundError: If no other run reports this metric.
        """
        history = self._history_repository.get_run_history(task_name)
        candidates = [
            run
            for run in history.runs
            if run.run_id != candidate_run_id and self._metric_name in run.metric_values
        ]
        if not candidates:
            _LOGGER.error(
                "No run with metric=%s found for task_name=%s (excluding %s)",
                self._metric_name,
                task_name,
                candidate_run_id,
            )
            raise BaselineNotFoundError(
                f"No run with metric {self._metric_name!r} found for task {task_name!r} "
                f"(excluding {candidate_run_id!r})"
            )

        best = max(candidates, key=lambda run: run.metric_values[self._metric_name])
        _LOGGER.info(
            "Resolved best-%s baseline: run_id=%s value=%.4f",
            self._metric_name,
            best.run_id,
            best.metric_values[self._metric_name],
        )
        return BaselineReference(
            strategy_name=self.name,
            resolved_run_id=best.run_id,
            resolved_at=datetime.now(UTC),
            details={
                "metric_name": self._metric_name,
                "metric_value": best.metric_values[self._metric_name],
            },
        )
