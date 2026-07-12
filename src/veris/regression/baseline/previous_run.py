"""Baseline strategy: the run immediately preceding the candidate, chronologically."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.regression.baseline.base import BaselineStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.models import BaselineReference
from veris.regression.repository import RunHistoryRepository

_LOGGER = logging.getLogger(__name__)


class PreviousRunStrategy(BaselineStrategy):
    """Uses the run that ran immediately before the candidate as the baseline."""

    name = "previous_run"

    def __init__(self, history_repository: RunHistoryRepository) -> None:
        """Initialize the strategy.

        Args:
            history_repository: The run history to search.
        """
        self._history_repository = history_repository

    def resolve(self, *, task_name: str, candidate_run_id: str) -> BaselineReference:
        """Resolve the run immediately before `candidate_run_id` in the task's history.

        Args:
            task_name: The task both runs belong to.
            candidate_run_id: The run id being evaluated against a baseline.

        Returns:
            A `BaselineReference` for the preceding run.

        Raises:
            BaselineNotFoundError: If the candidate isn't in history, or is
                the oldest run (nothing precedes it).
        """
        history = self._history_repository.get_run_history(task_name)
        run_ids = [run.run_id for run in history.runs]
        try:
            index = run_ids.index(candidate_run_id)
        except ValueError as exc:
            _LOGGER.error("Candidate run not found in history: run_id=%s", candidate_run_id)
            raise BaselineNotFoundError(
                f"Candidate run {candidate_run_id!r} not found in history for task {task_name!r}"
            ) from exc
        if index == 0:
            _LOGGER.error("No run precedes candidate: run_id=%s", candidate_run_id)
            raise BaselineNotFoundError(
                f"No run precedes {candidate_run_id!r} for task {task_name!r}"
            )

        previous = history.runs[index - 1]
        _LOGGER.info("Resolved previous run baseline: run_id=%s", previous.run_id)
        return BaselineReference(
            strategy_name=self.name,
            resolved_run_id=previous.run_id,
            resolved_at=datetime.now(UTC),
            details={"candidate_run_id": candidate_run_id},
        )
