"""Baseline strategy: the most recent run with zero failed predictions."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.regression.baseline.base import BaselineStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.models import BaselineReference
from veris.regression.repository import RunHistoryRepository

_LOGGER = logging.getLogger(__name__)


class LatestSuccessfulRunStrategy(BaselineStrategy):
    """Uses the most recent fully-successful run (excluding the candidate) as the baseline."""

    name = "latest_successful_run"

    def __init__(self, history_repository: RunHistoryRepository) -> None:
        """Initialize the strategy.

        Args:
            history_repository: The run history to search.
        """
        self._history_repository = history_repository

    def resolve(self, *, task_name: str, candidate_run_id: str) -> BaselineReference:
        """Resolve the most recent fully-successful run, excluding the candidate.

        Args:
            task_name: The task both runs belong to.
            candidate_run_id: The run id being evaluated against a baseline.

        Returns:
            A `BaselineReference` for the latest successful run.

        Raises:
            BaselineNotFoundError: If no other fully-successful run exists.
        """
        history = self._history_repository.get_run_history(task_name)
        candidates = [
            run
            for run in history.runs
            if run.run_id != candidate_run_id and run.is_fully_successful
        ]
        if not candidates:
            _LOGGER.error(
                "No fully successful run found for task_name=%s (excluding %s)",
                task_name,
                candidate_run_id,
            )
            raise BaselineNotFoundError(
                f"No fully successful run found for task {task_name!r} "
                f"(excluding {candidate_run_id!r})"
            )

        latest = max(candidates, key=lambda run: run.started_at)
        _LOGGER.info("Resolved latest successful run baseline: run_id=%s", latest.run_id)
        return BaselineReference(
            strategy_name=self.name,
            resolved_run_id=latest.run_id,
            resolved_at=datetime.now(UTC),
            details={},
        )
