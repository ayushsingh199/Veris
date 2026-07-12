"""Tests for the abstract RunRepository / EvaluationRepository interfaces.

No concrete implementation exists yet (SQLite is deliberately deferred).
These tests confirm the interfaces cannot be used incompletely and that a
well-formed concrete implementation is possible.
"""

from __future__ import annotations

import pytest

from veris.evaluation.repository import EvaluationRepository, RunRepository
from veris.evaluation.results import EvaluationResult, EvaluationSummary


def test_run_repository_cannot_be_instantiated_directly() -> None:
    """RunRepository is abstract and cannot be instantiated on its own."""
    with pytest.raises(TypeError):
        RunRepository()  # type: ignore[abstract]


def test_evaluation_repository_cannot_be_instantiated_directly() -> None:
    """EvaluationRepository is abstract and cannot be instantiated on its own."""
    with pytest.raises(TypeError):
        EvaluationRepository()  # type: ignore[abstract]


def test_run_repository_is_fully_implementable() -> None:
    """A minimal concrete subclass implementing every abstract method can be instantiated."""

    class _InMemoryRunRepository(RunRepository):
        def __init__(self) -> None:
            self._runs: dict[str, EvaluationSummary] = {}

        def save_run(self, summary: EvaluationSummary) -> None:
            self._runs[summary.run_id] = summary

        def get_run(self, run_id: str) -> EvaluationSummary:
            return self._runs[run_id]

        def list_runs(self) -> list[str]:
            return list(self._runs)

    repository = _InMemoryRunRepository()
    assert repository.list_runs() == []


def test_evaluation_repository_is_fully_implementable() -> None:
    """A minimal concrete subclass implementing every abstract method can be instantiated."""

    class _InMemoryEvaluationRepository(EvaluationRepository):
        def __init__(self) -> None:
            self._evaluations: dict[str, EvaluationResult] = {}

        def save_evaluation(self, result: EvaluationResult) -> None:
            self._evaluations[result.run_id] = result

        def get_evaluation(self, run_id: str) -> EvaluationResult:
            return self._evaluations[run_id]

        def list_evaluations(self, task_name: str | None = None) -> list[str]:
            return [
                run_id
                for run_id, result in self._evaluations.items()
                if task_name is None or result.task.task_name == task_name
            ]

    repository = _InMemoryEvaluationRepository()
    assert repository.list_evaluations() == []
