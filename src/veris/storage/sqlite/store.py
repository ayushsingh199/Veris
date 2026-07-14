"""`SQLiteRunStore`: the concrete SQLite/SQLAlchemy `RunStore` implementation.

A thin facade over four composed, single-responsibility helpers
(`_RunWriter`, `_RunReader`, `_RunQueries`, `_ComparisonStore`) — composition
over inheritance, per the project's architecture guidelines. Every method
here is one line: delegate and return.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from veris.evaluation.results import ArtifactManifest, EvaluationResult, EvaluationSummary
from veris.regression.models import RunMetadata
from veris.regression.reports import ComparisonManifest, RegressionResult
from veris.regression.repository import ComparisonRepository
from veris.storage.database import Database
from veris.storage.run_store import RunStore
from veris.storage.sqlite.comparisons import _ComparisonStore
from veris.storage.sqlite.queries import _RunQueries
from veris.storage.sqlite.reader import _RunReader
from veris.storage.sqlite.writer import _RunWriter


class SQLiteRunStore(RunStore, ComparisonRepository):
    """SQLite-backed `RunStore`. Also implements `ComparisonRepository` (Part H)."""

    def __init__(self, database: Database) -> None:
        """Initialize the store and its composed helpers.

        Args:
            database: The database to persist to and query. Call
                `database.create_schema()` before first use.
        """
        self._database = database
        self._writer = _RunWriter(database)
        self._reader = _RunReader(database)
        self._queries = _RunQueries(database)
        self._comparisons = _ComparisonStore(database)

    @property
    def database(self) -> Database:
        """The underlying `Database`, exposed for lifecycle management (e.g. graceful shutdown)."""
        return self._database

    def save_run(self, result: EvaluationResult, tags: Sequence[str] = ()) -> RunMetadata:
        """See `RunStore.save_run`."""
        return self._writer.save_run(result, tags)

    def save_summary_only(self, summary: EvaluationSummary) -> None:
        """Persist (or refresh) a bare run summary. Used by `SQLiteRunRepository`."""
        self._writer.save_summary_only(summary)

    def tag_run(self, run_id: str, tag: str) -> None:
        """See `RunStore.tag_run`."""
        self._writer.tag_run(run_id, tag)

    def delete_run(self, run_id: str) -> None:
        """See `RunStore.delete_run`."""
        self._writer.delete_run(run_id)

    def get_run(self, run_id: str) -> EvaluationResult:
        """See `RunStore.get_run`."""
        return self._reader.get_run(run_id)

    def get_summary(self, run_id: str) -> EvaluationSummary:
        """See `RunStore.get_summary`."""
        return self._reader.get_summary(run_id)

    def get_artifact_manifest(self, run_id: str) -> ArtifactManifest:
        """See `RunStore.get_artifact_manifest`."""
        return self._reader.get_artifact_manifest(run_id)

    def get_run_metadata(self, run_id: str) -> RunMetadata:
        """See `RunStore.get_run_metadata`."""
        return self._reader.get_run_metadata(run_id)

    def list_runs(self, task_name: str | None = None) -> list[RunMetadata]:
        """See `RunStore.list_runs`."""
        return self._queries.list_runs(task_name)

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
        """See `RunStore.query_runs`."""
        return self._queries.query_runs(
            task_name=task_name,
            provider=provider,
            model=model,
            prompt_version=prompt_version,
            dataset_version=dataset_version,
            tag=tag,
            started_after=started_after,
            started_before=started_before,
        )

    def get_latest_run(self, task_name: str) -> RunMetadata:
        """See `RunStore.get_latest_run`."""
        return self._queries.get_latest_run(task_name)

    def get_best_run(self, task_name: str, metric_name: str = "accuracy") -> RunMetadata:
        """See `RunStore.get_best_run`."""
        return self._queries.get_best_run(task_name, metric_name)

    def get_baseline_run(self, task_name: str, tag: str = "baseline") -> RunMetadata:
        """See `RunStore.get_baseline_run`."""
        return self._queries.get_baseline_run(task_name, tag)

    def get_runs_by_tag(self, tag: str, task_name: str | None = None) -> list[RunMetadata]:
        """See `RunStore.get_runs_by_tag`."""
        return self._queries.get_runs_by_tag(tag, task_name)

    def save_comparison(self, result: RegressionResult) -> ComparisonManifest:
        """See `veris.regression.repository.ComparisonRepository.save_comparison`."""
        return self._comparisons.save_comparison(result)

    def get_comparison(self, comparison_id: str) -> RegressionResult:
        """See `veris.regression.repository.ComparisonRepository.get_comparison`."""
        return self._comparisons.get_comparison(comparison_id)

    def list_comparisons(self, task_name: str | None = None) -> list[str]:
        """See `veris.regression.repository.ComparisonRepository.list_comparisons`."""
        return self._comparisons.list_comparisons(task_name)

    def query_comparisons(
        self,
        *,
        task_name: str | None = None,
        severity: str | None = None,
        compared_after: datetime | None = None,
        compared_before: datetime | None = None,
    ) -> list[str]:
        """See `_ComparisonStore.query_comparisons`."""
        return self._comparisons.query_comparisons(
            task_name=task_name,
            severity=severity,
            compared_after=compared_after,
            compared_before=compared_before,
        )
