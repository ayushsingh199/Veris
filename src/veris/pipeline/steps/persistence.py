"""`PersistenceStep`: saves the candidate run (and its comparison) to a `RunStore`.

Wraps `RunStore`/`ComparisonRepository` — no SQL or ORM logic here. Optional
and a no-op when no store is configured, matching every other zero-config
default in Veris: a pipeline that never wires up persistence still runs
end-to-end using the metadata `EvaluationStep` already derived in-memory.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.models import PipelineContext
from veris.pipeline.step import PipelineStep
from veris.regression.repository import ComparisonRepository
from veris.storage.run_store import RunStore

_LOGGER = logging.getLogger(__name__)


class PersistenceStep(PipelineStep):
    """Persists the candidate run and its comparison, if a store is configured."""

    name = "persistence"
    required = False

    def __init__(
        self,
        *,
        run_store: RunStore | None = None,
        comparison_repository: ComparisonRepository | None = None,
        tags: Sequence[str] = (),
    ) -> None:
        """Initialize the step.

        Args:
            run_store: Persists the run. If `None`, this step is a no-op.
            comparison_repository: Persists the regression comparison, if
                one exists. Typically the same object as `run_store` (e.g.
                a `SQLiteRunStore`, which implements both ports).
            tags: Tags to assign to the run as part of the same save transaction.
        """
        self._run_store = run_store
        self._comparison_repository = comparison_repository
        self._tags = tuple(tags)

    async def run(self, context: PipelineContext) -> PipelineContext:
        """Save the run (and comparison) via the configured store(s).

        Args:
            context: The pipeline state so far; must already have
                `evaluation_result` set by `EvaluationStep`.

        Returns:
            `context` with `run_metadata` overwritten by the authoritative,
            persisted copy and `history` populated, if `run_store` is
            configured; otherwise `context` unchanged.

        Raises:
            MissingStepOutputError: If `EvaluationStep` has not run yet.
            DuplicateRunError: If a run with this run id already exists.
            StorageError: If persistence fails.
        """
        evaluation_result = context.evaluation_result
        if evaluation_result is None:
            raise MissingStepOutputError(
                "PersistenceStep requires EvaluationStep to have populated "
                "context.evaluation_result first"
            )

        if self._run_store is None:
            _LOGGER.info("No RunStore configured; skipping persistence")
            return context

        run_metadata = self._run_store.save_run(evaluation_result, tags=self._tags)
        context.run_metadata = run_metadata
        context.history = self._run_store.query_runs(task_name=context.task.task_name)

        if self._comparison_repository is not None and context.regression_result is not None:
            self._comparison_repository.save_comparison(context.regression_result)

        _LOGGER.info("Persisted run: run_id=%s", run_metadata.run_id)
        return context
