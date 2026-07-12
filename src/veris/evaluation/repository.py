"""Abstract storage interfaces for run history and evaluation results.

Deliberately unimplemented in this phase — SQLite (or another backend)
comes later. Defining the interfaces now means callers can already depend
on them, and a concrete adapter can be dropped in later without touching
anything else.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.evaluation.results import EvaluationResult, EvaluationSummary


class RunRepository(ABC):
    """Storage-agnostic interface for run metadata/history (e.g. a run index)."""

    @abstractmethod
    def save_run(self, summary: EvaluationSummary) -> None:
        """Persist a run's summary for later lookup.

        Args:
            summary: The completed run's summary.
        """

    @abstractmethod
    def get_run(self, run_id: str) -> EvaluationSummary:
        """Retrieve a previously saved run summary.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `EvaluationSummary`.

        Raises:
            EvaluationError: If no run with that id has been saved.
        """

    @abstractmethod
    def list_runs(self) -> list[str]:
        """Return the ids of all saved runs.

        Returns:
            A list of run ids.
        """


class EvaluationRepository(ABC):
    """Storage-agnostic interface for full evaluation results (predictions + summary).

    Intended to back future cross-run comparison and regression detection.
    """

    @abstractmethod
    def save_evaluation(self, result: EvaluationResult) -> None:
        """Persist a complete evaluation result.

        Args:
            result: The evaluation result to persist.
        """

    @abstractmethod
    def get_evaluation(self, run_id: str) -> EvaluationResult:
        """Retrieve a previously saved evaluation result.

        Args:
            run_id: The run identifier to look up.

        Returns:
            The stored `EvaluationResult`.

        Raises:
            EvaluationError: If no evaluation with that id has been saved.
        """

    @abstractmethod
    def list_evaluations(self, task_name: str | None = None) -> list[str]:
        """Return the run ids of saved evaluations, optionally filtered by task.

        Args:
            task_name: If given, only return runs for this task name.

        Returns:
            A list of run ids.
        """
