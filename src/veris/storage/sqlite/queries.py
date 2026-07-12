"""`_RunQueries`: multi-run listing and filtering (Part E's real-world query use cases).

Every method here is read-only and returns `RunMetadata`, never a full
`EvaluationResult` — callers that need predictions should follow up with
`_RunReader.get_run(run_id)` for the specific run they care about.
"""

from __future__ import annotations

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from veris.regression.models import RunMetadata
from veris.storage.database import Database
from veris.storage.exceptions import RunNotFoundInStoreError, StorageError
from veris.storage.mappers import run_row_to_metadata
from veris.storage.orm.runs import RunRow, RunTagRow

_LOGGER = logging.getLogger(__name__)


class _RunQueries:
    """Handles every multi-run listing/filtering path against the `runs` table."""

    def __init__(self, database: Database) -> None:
        """Initialize the query engine.

        Args:
            database: The database to query.
        """
        self._database = database

    def list_runs(self, task_name: str | None = None) -> list[RunMetadata]:
        """List every persisted run, optionally filtered by task.

        Args:
            task_name: If given, only return runs for this task name.

        Returns:
            Matching runs' `RunMetadata`, ordered oldest to newest.
        """
        return self.query_runs(task_name=task_name)

    def query_runs(
        self,
        *,
        task_name: str | None = None,
        provider: str | None = None,
        model: str | None = None,
        prompt_version: str | None = None,
        dataset_version: str | None = None,
        tag: str | None = None,
        started_after: datetime | None = None,
        started_before: datetime | None = None,
    ) -> list[RunMetadata]:
        """List runs matching every given filter (filters are combined with AND).

        Args:
            task_name: Only runs for this task name.
            provider: Only runs that used this LLM provider.
            model: Only runs that evaluated this model.
            prompt_version: Only runs that used this prompt version.
            dataset_version: Only runs that used this dataset version.
            tag: Only runs carrying this tag.
            started_after: Only runs that started at or after this time.
            started_before: Only runs that started at or before this time.

        Returns:
            Matching runs' `RunMetadata`, ordered oldest to newest.

        Raises:
            StorageError: If the query fails.
        """
        with self._database.session() as session:
            try:
                stmt = select(RunRow).order_by(RunRow.started_at)
                if tag is not None:
                    stmt = stmt.join(RunTagRow, RunTagRow.run_id == RunRow.run_id).where(
                        RunTagRow.tag == tag
                    )
                if task_name is not None:
                    stmt = stmt.where(RunRow.task_name == task_name)
                if provider is not None:
                    stmt = stmt.where(RunRow.provider == provider)
                if model is not None:
                    stmt = stmt.where(RunRow.model == model)
                if prompt_version is not None:
                    stmt = stmt.where(RunRow.prompt_version == prompt_version)
                if dataset_version is not None:
                    stmt = stmt.where(RunRow.dataset_version == dataset_version)
                if started_after is not None:
                    stmt = stmt.where(RunRow.started_at >= started_after)
                if started_before is not None:
                    stmt = stmt.where(RunRow.started_at <= started_before)
                run_rows = session.execute(stmt).scalars().all()
            except SQLAlchemyError as exc:
                _LOGGER.exception("Failed to query runs")
                raise StorageError(f"Failed to query runs: {exc}") from exc
            return [self._to_metadata(row) for row in run_rows]

    def get_latest_run(self, task_name: str) -> RunMetadata:
        """Return the most recently started run for a task.

        Args:
            task_name: The task to look up.

        Returns:
            The most recent run's `RunMetadata`.

        Raises:
            RunNotFoundInStoreError: If no runs exist for `task_name`.
        """
        runs = self.query_runs(task_name=task_name)
        if not runs:
            raise RunNotFoundInStoreError(f"No runs found for task {task_name!r}")
        return runs[-1]

    def get_best_run(self, task_name: str, metric_name: str = "accuracy") -> RunMetadata:
        """Return the run with the highest value for a given metric.

        Args:
            task_name: The task to look up.
            metric_name: The metric to maximize.

        Returns:
            The best-scoring run's `RunMetadata`.

        Raises:
            RunNotFoundInStoreError: If no run for `task_name` has a value for `metric_name`.
        """
        candidates = [
            run for run in self.query_runs(task_name=task_name) if metric_name in run.metric_values
        ]
        if not candidates:
            raise RunNotFoundInStoreError(
                f"No run for task {task_name!r} has a value for metric {metric_name!r}"
            )
        return max(candidates, key=lambda run: run.metric_values[metric_name])

    def get_baseline_run(self, task_name: str, tag: str = "baseline") -> RunMetadata:
        """Return the most recent run for a task carrying a given baseline tag.

        Args:
            task_name: The task the baseline run must belong to.
            tag: The tag identifying the baseline.

        Returns:
            The tagged run's `RunMetadata`.

        Raises:
            RunNotFoundInStoreError: If no run for `task_name` carries that tag.
        """
        runs = self.get_runs_by_tag(tag, task_name=task_name)
        if not runs:
            raise RunNotFoundInStoreError(f"No run for task {task_name!r} carries tag {tag!r}")
        return runs[-1]

    def get_runs_by_tag(self, tag: str, task_name: str | None = None) -> list[RunMetadata]:
        """List every run carrying a given tag, optionally filtered by task.

        Args:
            tag: The tag to look up.
            task_name: If given, only return runs for this task name.

        Returns:
            Matching runs' `RunMetadata`, ordered oldest to newest.
        """
        return self.query_runs(task_name=task_name, tag=tag)

    def _to_metadata(self, run_row: RunRow) -> RunMetadata:
        """Convert a loaded `RunRow` (with `tags` accessible) into `RunMetadata`.

        Args:
            run_row: The run row to convert.

        Returns:
            The reconstructed `RunMetadata`.
        """
        tags = sorted(tag_row.tag for tag_row in run_row.tags)
        return run_row_to_metadata(run_row, tags)
