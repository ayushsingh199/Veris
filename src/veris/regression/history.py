"""Filesystem-backed implementation of the `RunHistoryRepository` port.

Built entirely on top of `ArtifactRepository` (composition, not
inheritance) — it never reads `predictions.json`, only the lightweight
`task.json`/`summary.json` artifacts already written by Phase 5. Labels
(for `NamedBaselineStrategy`) are stored in a small JSON sidecar file,
independent of the artifact store itself.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from veris.evaluation.artifacts import ArtifactRepository
from veris.evaluation.exceptions import ArtifactNotFoundError
from veris.regression.exceptions import BaselineNotFoundError, RunNotFoundError
from veris.regression.models import RunHistory, RunMetadata
from veris.regression.repository import RunHistoryRepository

_LOGGER = logging.getLogger(__name__)


class ArtifactRunHistoryRepository(RunHistoryRepository):
    """Derives run history from `ArtifactRepository` — no separate save step."""

    def __init__(
        self,
        artifact_repository: ArtifactRepository,
        labels_path: str | Path = "artifacts/_labels.json",
    ) -> None:
        """Initialize the repository.

        Args:
            artifact_repository: The artifact store to read run data from.
            labels_path: Where to persist the label -> run_id sidecar file.
        """
        self._artifact_repository = artifact_repository
        self._labels_path = Path(labels_path)

    def get_run_metadata(self, run_id: str) -> RunMetadata:
        """Build a `RunMetadata` from a run's task and summary artifacts.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The run's `RunMetadata`.

        Raises:
            RunNotFoundError: If no artifacts exist for `run_id`.
        """
        try:
            task = self._artifact_repository.load_task(run_id)
            summary = self._artifact_repository.load_summary(run_id)
            manifest = self._artifact_repository.load_manifest(run_id)
        except ArtifactNotFoundError as exc:
            _LOGGER.error("No run found: run_id=%s", run_id)
            raise RunNotFoundError(f"No run found with id {run_id!r}") from exc

        return RunMetadata(
            run_id=run_id,
            task_name=task.task_name,
            model=task.model,
            provider=task.provider,
            prompt_version=task.prompt_version,
            dataset_version=task.dataset_version,
            started_at=summary.started_at,
            completed_at=summary.completed_at,
            total_records=summary.total_records,
            successful_predictions=summary.successful_predictions,
            failed_predictions=summary.failed_predictions,
            metric_values={m.metric_name: m.value for m in summary.metrics},
            artifact_dir=manifest.artifact_dir,
            labels=self._labels_for_run(run_id),
        )

    def list_run_ids(self, task_name: str) -> list[str]:
        """List every run id belonging to a task.

        Args:
            task_name: The task to list runs for.

        Returns:
            A list of matching run ids.
        """
        matching = []
        for run_id in self._artifact_repository.list_runs():
            try:
                task = self._artifact_repository.load_task(run_id)
            except ArtifactNotFoundError:
                continue
            if task.task_name == task_name:
                matching.append(run_id)
        return matching

    def get_latest_run(self, task_name: str) -> RunMetadata:
        """Return the most recently completed run for a task.

        Args:
            task_name: The task to look up.

        Returns:
            The most recent run's `RunMetadata`.

        Raises:
            RunNotFoundError: If no runs exist for `task_name`.
        """
        history = self.get_run_history(task_name)
        if not history.runs:
            _LOGGER.error("No runs found for task_name=%s", task_name)
            raise RunNotFoundError(f"No runs found for task {task_name!r}")
        return history.runs[-1]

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
        run_id = self._read_labels().get(label)
        if run_id is None:
            _LOGGER.error("No run labeled %r", label)
            raise BaselineNotFoundError(f"No run is labeled {label!r}")
        metadata = self.get_run_metadata(run_id)
        if metadata.task_name != task_name:
            _LOGGER.error(
                "Label %r belongs to task=%s, not %s", label, metadata.task_name, task_name
            )
            raise BaselineNotFoundError(
                f"Run labeled {label!r} belongs to task {metadata.task_name!r}, not {task_name!r}"
            )
        return metadata

    def label_run(self, run_id: str, label: str) -> None:
        """Assign a label to a run, reassigning it if already in use.

        Args:
            run_id: The run identifier to label.
            label: The label to assign.

        Raises:
            RunNotFoundError: If no run with that id exists.
        """
        self.get_run_metadata(run_id)  # raises RunNotFoundError if missing
        labels = self._read_labels()
        labels[label] = run_id
        self._write_labels(labels)
        _LOGGER.info("Labeled run_id=%s with label=%s", run_id, label)

    def get_run_history(self, task_name: str) -> RunHistory:
        """Return the full, chronologically ordered run history for a task.

        Args:
            task_name: The task to build history for.

        Returns:
            A `RunHistory` ordered from oldest to newest.
        """
        run_ids = self.list_run_ids(task_name)
        runs = sorted(
            (self.get_run_metadata(run_id) for run_id in run_ids), key=lambda m: m.started_at
        )
        return RunHistory(task_name=task_name, runs=runs)

    def _labels_for_run(self, run_id: str) -> list[str]:
        """Return every label currently assigned to a run.

        Args:
            run_id: The run identifier to look up labels for.

        Returns:
            Labels pointing at `run_id`, sorted alphabetically.
        """
        return sorted(
            label
            for label, labeled_run_id in self._read_labels().items()
            if labeled_run_id == run_id
        )

    def _read_labels(self) -> dict[str, str]:
        """Read the label -> run_id sidecar file.

        Returns:
            The current label mapping, or an empty dict if none exists yet.
        """
        if not self._labels_path.is_file():
            return {}
        return dict(json.loads(self._labels_path.read_text(encoding="utf-8")))

    def _write_labels(self, labels: dict[str, str]) -> None:
        """Write the label -> run_id sidecar file.

        Args:
            labels: The full label mapping to persist.
        """
        self._labels_path.parent.mkdir(parents=True, exist_ok=True)
        self._labels_path.write_text(json.dumps(labels, indent=2), encoding="utf-8")
