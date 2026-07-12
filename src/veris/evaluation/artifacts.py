"""Artifact storage port: the `ArtifactRepository` interface.

Part D requires real artifacts on disk; Part G requires the storage
abstraction to be swappable later (e.g. S3) without touching the runner.
See `filesystem_artifacts.py` for today's concrete implementation.

Read-back methods (`list_runs`, `load_task`, `load_summary`,
`load_predictions`, `load_result`) exist so downstream consumers — notably
`veris.regression`'s run history and diff engine — can consume artifacts
without recomputing anything, per clean CRUD symmetry with `save()`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import ArtifactManifest, EvaluationResult, EvaluationSummary


class ArtifactRepository(ABC):
    """Storage-agnostic interface for persisting and retrieving run artifacts."""

    @abstractmethod
    def save(self, result: EvaluationResult) -> ArtifactManifest:
        """Persist an evaluation run's artifacts.

        Args:
            result: The completed evaluation result to persist.

        Returns:
            A manifest describing what was written and where.
        """

    @abstractmethod
    def load_manifest(self, run_id: str) -> ArtifactManifest:
        """Load a previously saved run's artifact manifest.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The `ArtifactManifest` for that run.

        Raises:
            ArtifactNotFoundError: If no artifacts exist for `run_id`.
        """

    @abstractmethod
    def list_runs(self) -> list[str]:
        """List every run id with saved artifacts.

        Returns:
            A list of run ids, in no particular order.
        """

    @abstractmethod
    def load_task(self, run_id: str) -> EvaluationTask:
        """Load the `EvaluationTask` a run was executed with.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The `EvaluationTask` stored in that run's `metadata.json`.

        Raises:
            ArtifactNotFoundError: If no artifacts exist for `run_id`.
        """

    @abstractmethod
    def load_summary(self, run_id: str) -> EvaluationSummary:
        """Load a run's `EvaluationSummary`.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The `EvaluationSummary` stored in that run's `summary.json`.

        Raises:
            ArtifactNotFoundError: If no artifacts exist for `run_id`.
        """

    @abstractmethod
    def load_predictions(self, run_id: str) -> list[PredictionRecord]:
        """Load a run's predictions.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The `PredictionRecord` list stored in that run's `predictions.json`.

        Raises:
            ArtifactNotFoundError: If no artifacts exist for `run_id`.
        """

    @abstractmethod
    def load_result(self, run_id: str) -> EvaluationResult:
        """Load a run's full `EvaluationResult`, reconstructed from its artifacts.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The reconstructed `EvaluationResult`.

        Raises:
            ArtifactNotFoundError: If no artifacts exist for `run_id`.
        """
