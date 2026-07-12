"""Baseline strategy: a hardcoded, specific run id."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.regression.baseline.base import BaselineStrategy
from veris.regression.exceptions import BaselineNotFoundError, RunNotFoundError
from veris.regression.models import BaselineReference
from veris.regression.repository import RunHistoryRepository

_LOGGER = logging.getLogger(__name__)


class SpecificRunStrategy(BaselineStrategy):
    """Always uses one hardcoded run id as the baseline, regardless of the candidate."""

    name = "specific_run"

    def __init__(self, history_repository: RunHistoryRepository, run_id: str) -> None:
        """Initialize the strategy.

        Args:
            history_repository: The run history to look the run up in.
            run_id: The run id to always use as the baseline.
        """
        self._history_repository = history_repository
        self._run_id = run_id

    def resolve(self, *, task_name: str, candidate_run_id: str) -> BaselineReference:
        """Resolve this strategy's fixed run id as the baseline.

        Args:
            task_name: The task the baseline run must belong to.
            candidate_run_id: The run id being evaluated (unused; provided
                for interface consistency with other strategies).

        Returns:
            A `BaselineReference` for the fixed run.

        Raises:
            BaselineNotFoundError: If the run doesn't exist, or belongs to
                a different task.
        """
        try:
            metadata = self._history_repository.get_run_metadata(self._run_id)
        except RunNotFoundError as exc:
            _LOGGER.error("Specific baseline run not found: run_id=%s", self._run_id)
            raise BaselineNotFoundError(f"No run found with id {self._run_id!r}") from exc

        if metadata.task_name != task_name:
            _LOGGER.error(
                "Specific baseline run belongs to a different task: run_id=%s task=%s expected=%s",
                self._run_id,
                metadata.task_name,
                task_name,
            )
            raise BaselineNotFoundError(
                f"Run {self._run_id!r} belongs to task {metadata.task_name!r}, not {task_name!r}"
            )

        _LOGGER.info("Resolved specific run baseline: run_id=%s", metadata.run_id)
        return BaselineReference(
            strategy_name=self.name,
            resolved_run_id=metadata.run_id,
            resolved_at=datetime.now(UTC),
            details={},
        )
