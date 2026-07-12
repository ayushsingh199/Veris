"""Abstract storage interfaces for run history and comparison history.

`RunHistoryRepository` has a concrete filesystem-backed implementation
(`veris.regression.history.ArtifactRunHistoryRepository`) because baseline
strategies must work against real data to be testable. `ComparisonRepository`
stays a pure interface — no SQLite (or any other backend) yet, matching
Phase 5's `RunRepository`/`EvaluationRepository`. Both are designed so a
future database implementation can retrieve the latest run, named
baselines, run history, specific run ids, and comparison history
efficiently — that's the whole point of defining them now.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.regression.models import RunHistory, RunMetadata
from veris.regression.reports import ComparisonManifest, RegressionResult


class RunHistoryRepository(ABC):
    """Storage-agnostic interface for querying evaluation run history."""

    @abstractmethod
    def get_run_metadata(self, run_id: str) -> RunMetadata:
        """Return metadata for a specific run.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `RunMetadata`.

        Raises:
            RunNotFoundError: If no run with that id exists.
        """

    @abstractmethod
    def list_run_ids(self, task_name: str) -> list[str]:
        """List every run id for a task.

        Args:
            task_name: The task to list runs for.

        Returns:
            A list of run ids, in no particular order.
        """

    @abstractmethod
    def get_latest_run(self, task_name: str) -> RunMetadata:
        """Return the most recently completed run for a task.

        Args:
            task_name: The task to look up.

        Returns:
            The most recent run's `RunMetadata`.

        Raises:
            RunNotFoundError: If no runs exist for `task_name`.
        """

    @abstractmethod
    def get_run_by_label(self, task_name: str, label: str) -> RunMetadata:
        """Return the run currently holding a given label.

        Args:
            task_name: The task the labeled run must belong to.
            label: The label to look up, e.g. 'production-baseline'.

        Returns:
            The labeled run's `RunMetadata`.

        Raises:
            BaselineNotFoundError: If no run holds that label for that task.
        """

    @abstractmethod
    def label_run(self, run_id: str, label: str) -> None:
        """Assign a label to a run, reassigning it if already in use.

        Args:
            run_id: The run identifier to label.
            label: The label to assign.

        Raises:
            RunNotFoundError: If no run with that id exists.
        """

    @abstractmethod
    def get_run_history(self, task_name: str) -> RunHistory:
        """Return the full, chronologically ordered run history for a task.

        Args:
            task_name: The task to build history for.

        Returns:
            A `RunHistory` ordered from oldest to newest.
        """


class ComparisonRepository(ABC):
    """Storage-agnostic interface for persisting and retrieving regression comparisons.

    No concrete implementation exists yet — comparison persistence is
    deliberately deferred, same as Phase 5's `RunRepository`/`EvaluationRepository`.
    """

    @abstractmethod
    def save_comparison(self, result: RegressionResult) -> ComparisonManifest:
        """Persist a regression comparison result.

        Args:
            result: The comparison result to persist.

        Returns:
            A manifest describing what was written and where.
        """

    @abstractmethod
    def get_comparison(self, comparison_id: str) -> RegressionResult:
        """Retrieve a previously saved comparison result.

        Args:
            comparison_id: The comparison identifier to look up.

        Returns:
            The stored `RegressionResult`.

        Raises:
            RegressionError: If no comparison with that id has been saved.
        """

    @abstractmethod
    def list_comparisons(self, task_name: str | None = None) -> list[str]:
        """Return the ids of saved comparisons, optionally filtered by task.

        Args:
            task_name: If given, only return comparisons for this task name.

        Returns:
            A list of comparison ids.
        """
