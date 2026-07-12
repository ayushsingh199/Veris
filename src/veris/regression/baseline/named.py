"""Baseline strategy: a human-assigned label, reassignable over time."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.regression.baseline.base import BaselineStrategy
from veris.regression.models import BaselineReference
from veris.regression.repository import RunHistoryRepository

_LOGGER = logging.getLogger(__name__)


class NamedBaselineStrategy(BaselineStrategy):
    """Uses whichever run currently holds a given label (e.g. 'production-baseline')."""

    name = "named_baseline"

    def __init__(self, history_repository: RunHistoryRepository, label: str) -> None:
        """Initialize the strategy.

        Args:
            history_repository: The run history to search.
            label: The label to resolve, e.g. 'production-baseline'.
        """
        self._history_repository = history_repository
        self._label = label

    def resolve(self, *, task_name: str, candidate_run_id: str) -> BaselineReference:
        """Resolve the run currently holding this strategy's label.

        Args:
            task_name: The task the labeled run must belong to.
            candidate_run_id: The run id being evaluated (unused; provided
                for interface consistency with other strategies).

        Returns:
            A `BaselineReference` for the labeled run.

        Raises:
            BaselineNotFoundError: If no run holds the label for this task.
        """
        metadata = self._history_repository.get_run_by_label(task_name, self._label)
        _LOGGER.info("Resolved named baseline: label=%s run_id=%s", self._label, metadata.run_id)
        return BaselineReference(
            strategy_name=self.name,
            resolved_run_id=metadata.run_id,
            resolved_at=datetime.now(UTC),
            details={"label": self._label},
        )
