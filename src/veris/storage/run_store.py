"""`RunStore`: the backend-agnostic persistence port for complete evaluation runs.

Everything that needs durable run storage — a future report generator, a
CI gate, an ad-hoc query script — should depend only on this interface,
never on SQLAlchemy or "SQLite" directly. `SQLiteRunStore`
(`veris.storage.sqlite`) is today's only implementation; a PostgreSQL or
DuckDB backend would be a new class satisfying the same contract, with no
change to any caller.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from datetime import datetime

from veris.evaluation.results import ArtifactManifest, EvaluationResult, EvaluationSummary
from veris.regression.models import RunMetadata


class RunStore(ABC):
    """Storage-agnostic interface for persisting and querying complete evaluation runs."""

    @abstractmethod
    def save_run(self, result: EvaluationResult, tags: Sequence[str] = ()) -> RunMetadata:
        """Persist a complete evaluation run in a single transaction.

        Args:
            result: The full evaluation result (task, predictions, summary) to persist.
            tags: Tags to assign to the run as part of the same transaction.

        Returns:
            The newly persisted run's `RunMetadata`.

        Raises:
            DuplicateRunError: If a run with this `run_id` already exists.
            StorageError: If persistence fails; no partial data is left behind.
        """

    @abstractmethod
    def get_run(self, run_id: str) -> EvaluationResult:
        """Load a run's full `EvaluationResult`, including every prediction.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The reconstructed `EvaluationResult`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """

    @abstractmethod
    def get_summary(self, run_id: str) -> EvaluationSummary:
        """Load a run's `EvaluationSummary`, without its predictions.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `EvaluationSummary`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """

    @abstractmethod
    def get_artifact_manifest(self, run_id: str) -> ArtifactManifest:
        """Load a run's artifact manifest.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `ArtifactManifest`.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """

    @abstractmethod
    def get_run_metadata(self, run_id: str) -> RunMetadata:
        """Load a run's lightweight, queryable `RunMetadata`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `RunMetadata`, including its current tags.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """

    @abstractmethod
    def list_runs(self, task_name: str | None = None) -> list[RunMetadata]:
        """List every persisted run, optionally filtered by task.

        Args:
            task_name: If given, only return runs for this task name.

        Returns:
            Matching runs' `RunMetadata`, in no particular order.
        """

    @abstractmethod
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
        """

    @abstractmethod
    def get_latest_run(self, task_name: str) -> RunMetadata:
        """Return the most recently started run for a task.

        Args:
            task_name: The task to look up.

        Returns:
            The most recent run's `RunMetadata`.

        Raises:
            RunNotFoundInStoreError: If no runs exist for `task_name`.
        """

    @abstractmethod
    def get_best_run(self, task_name: str, metric_name: str = "accuracy") -> RunMetadata:
        """Return the run with the highest value for a given metric.

        Args:
            task_name: The task to look up.
            metric_name: The metric to maximize, e.g. 'accuracy'.

        Returns:
            The best-scoring run's `RunMetadata`.

        Raises:
            RunNotFoundInStoreError: If no run for `task_name` has a value for `metric_name`.
        """

    @abstractmethod
    def get_baseline_run(self, task_name: str, tag: str = "baseline") -> RunMetadata:
        """Return the most recent run for a task carrying a given baseline tag.

        Args:
            task_name: The task the baseline run must belong to.
            tag: The tag identifying the baseline, e.g. 'baseline' or 'production'.

        Returns:
            The tagged run's `RunMetadata`.

        Raises:
            RunNotFoundInStoreError: If no run for `task_name` carries that tag.
        """

    @abstractmethod
    def tag_run(self, run_id: str, tag: str) -> None:
        """Assign a tag to a run. Idempotent: re-applying the same tag is a no-op.

        Args:
            run_id: The run identifier to tag.
            tag: The tag to assign, e.g. 'release-v1.2'.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """

    @abstractmethod
    def get_runs_by_tag(self, tag: str, task_name: str | None = None) -> list[RunMetadata]:
        """List every run carrying a given tag, optionally filtered by task.

        Args:
            tag: The tag to look up.
            task_name: If given, only return runs for this task name.

        Returns:
            Matching runs' `RunMetadata`, ordered oldest to newest.
        """

    @abstractmethod
    def delete_run(self, run_id: str) -> None:
        """Delete a run and everything that belongs to it (task, metrics, predictions, tags).

        Args:
            run_id: The run identifier to delete.

        Raises:
            RunNotFoundInStoreError: If no run with that id has been persisted.
        """
