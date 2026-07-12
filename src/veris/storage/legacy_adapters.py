"""SQLite implementations of every repository interface from Phases 5 and 6.

Each class is a thin translation layer over `SQLiteRunStore` — no
persistence logic is duplicated here. Storage-specific exceptions
(`veris.storage.exceptions.*`) are always caught and re-raised as the
exact exception types each interface originally declared, exactly like
`ArtifactRunHistoryRepository` does for `ArtifactNotFoundError` ->
`RunNotFoundError` in Phase 6.

`ComparisonRepository` needs no separate adapter here: `SQLiteRunStore`
implements it directly (see `veris.storage.sqlite.store`).
"""

from __future__ import annotations

from veris.evaluation.exceptions import EvaluationError
from veris.evaluation.repository import EvaluationRepository, RunRepository
from veris.evaluation.results import EvaluationResult, EvaluationSummary
from veris.regression.exceptions import BaselineNotFoundError, RunNotFoundError
from veris.regression.models import RunHistory, RunMetadata
from veris.regression.repository import RunHistoryRepository
from veris.storage.exceptions import RunNotFoundInStoreError, StorageError
from veris.storage.sqlite import SQLiteRunStore


class SQLiteRunRepository(RunRepository):
    """SQLite-backed implementation of the Phase 5 `RunRepository` interface."""

    def __init__(self, store: SQLiteRunStore) -> None:
        """Initialize the repository.

        Args:
            store: The SQLite-backed store to delegate to.
        """
        self._store = store

    def save_run(self, summary: EvaluationSummary) -> None:
        """Persist a run's summary for later lookup.

        Args:
            summary: The completed run's summary.
        """
        self._store.save_summary_only(summary)

    def get_run(self, run_id: str) -> EvaluationSummary:
        """Retrieve a previously saved run summary.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `EvaluationSummary`.

        Raises:
            EvaluationError: If no run with that id has been saved.
        """
        try:
            return self._store.get_summary(run_id)
        except RunNotFoundInStoreError as exc:
            raise EvaluationError(str(exc)) from exc

    def list_runs(self) -> list[str]:
        """Return the ids of all saved runs.

        Returns:
            A list of run ids.
        """
        return [run.run_id for run in self._store.list_runs()]


class SQLiteEvaluationRepository(EvaluationRepository):
    """SQLite-backed implementation of the Phase 5 `EvaluationRepository` interface."""

    def __init__(self, store: SQLiteRunStore) -> None:
        """Initialize the repository.

        Args:
            store: The SQLite-backed store to delegate to.
        """
        self._store = store

    def save_evaluation(self, result: EvaluationResult) -> None:
        """Persist a complete evaluation result.

        Args:
            result: The evaluation result to persist.

        Raises:
            EvaluationError: If a run with this id has already been saved.
        """
        try:
            self._store.save_run(result)
        except StorageError as exc:
            raise EvaluationError(str(exc)) from exc

    def get_evaluation(self, run_id: str) -> EvaluationResult:
        """Retrieve a previously saved evaluation result.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `EvaluationResult`.

        Raises:
            EvaluationError: If no evaluation with that id has been saved.
        """
        try:
            return self._store.get_run(run_id)
        except RunNotFoundInStoreError as exc:
            raise EvaluationError(str(exc)) from exc

    def list_evaluations(self, task_name: str | None = None) -> list[str]:
        """Return the run ids of saved evaluations, optionally filtered by task.

        Args:
            task_name: If given, only return runs for this task name.

        Returns:
            A list of run ids.
        """
        return [run.run_id for run in self._store.list_runs(task_name)]


class SQLiteRunHistoryRepository(RunHistoryRepository):
    """SQLite-backed implementation of the Phase 6 `RunHistoryRepository` interface."""

    def __init__(self, store: SQLiteRunStore) -> None:
        """Initialize the repository.

        Args:
            store: The SQLite-backed store to delegate to.
        """
        self._store = store

    def get_run_metadata(self, run_id: str) -> RunMetadata:
        """Return metadata for a specific run.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `RunMetadata`.

        Raises:
            RunNotFoundError: If no run with that id exists.
        """
        try:
            return self._store.get_run_metadata(run_id)
        except RunNotFoundInStoreError as exc:
            raise RunNotFoundError(str(exc)) from exc

    def list_run_ids(self, task_name: str) -> list[str]:
        """List every run id for a task.

        Args:
            task_name: The task to list runs for.

        Returns:
            A list of run ids, in no particular order.
        """
        return [run.run_id for run in self._store.list_runs(task_name)]

    def get_latest_run(self, task_name: str) -> RunMetadata:
        """Return the most recently completed run for a task.

        Args:
            task_name: The task to look up.

        Returns:
            The most recent run's `RunMetadata`.

        Raises:
            RunNotFoundError: If no runs exist for `task_name`.
        """
        try:
            return self._store.get_latest_run(task_name)
        except RunNotFoundInStoreError as exc:
            raise RunNotFoundError(str(exc)) from exc

    def get_run_by_label(self, task_name: str, label: str) -> RunMetadata:
        """Return the run currently holding a given label.

        Args:
            task_name: The task the labeled run must belong to.
            label: The label to look up.

        Returns:
            The labeled run's `RunMetadata`.

        Raises:
            BaselineNotFoundError: If no run holds that label for that task.
        """
        try:
            return self._store.get_baseline_run(task_name, tag=label)
        except RunNotFoundInStoreError as exc:
            raise BaselineNotFoundError(str(exc)) from exc

    def label_run(self, run_id: str, label: str) -> None:
        """Assign a label to a run, reassigning it if already in use.

        Args:
            run_id: The run identifier to label.
            label: The label to assign.

        Raises:
            RunNotFoundError: If no run with that id exists.
        """
        try:
            self._store.tag_run(run_id, label)
        except RunNotFoundInStoreError as exc:
            raise RunNotFoundError(str(exc)) from exc

    def get_run_history(self, task_name: str) -> RunHistory:
        """Return the full, chronologically ordered run history for a task.

        Args:
            task_name: The task to build history for.

        Returns:
            A `RunHistory` ordered from oldest to newest.
        """
        return RunHistory(task_name=task_name, runs=self._store.list_runs(task_name))
