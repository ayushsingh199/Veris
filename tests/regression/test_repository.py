"""Tests for the abstract RunHistoryRepository / ComparisonRepository interfaces.

`RunHistoryRepository` has a concrete implementation tested separately in
`test_history.py`. `ComparisonRepository` has none yet (deliberately, per
Part H) — these tests confirm the interface cannot be used incompletely
and that a well-formed concrete implementation is possible.
"""

from __future__ import annotations

import pytest

from veris.regression.reports import ComparisonManifest, RegressionResult
from veris.regression.repository import ComparisonRepository, RunHistoryRepository


def test_run_history_repository_cannot_be_instantiated_directly() -> None:
    """RunHistoryRepository is abstract and cannot be instantiated on its own."""
    with pytest.raises(TypeError):
        RunHistoryRepository()  # type: ignore[abstract]


def test_comparison_repository_cannot_be_instantiated_directly() -> None:
    """ComparisonRepository is abstract and cannot be instantiated on its own."""
    with pytest.raises(TypeError):
        ComparisonRepository()  # type: ignore[abstract]


def test_comparison_repository_is_fully_implementable() -> None:
    """A minimal concrete subclass implementing every abstract method can be instantiated."""

    class _InMemoryComparisonRepository(ComparisonRepository):
        def __init__(self) -> None:
            self._comparisons: dict[str, RegressionResult] = {}

        def save_comparison(self, result: RegressionResult) -> ComparisonManifest:
            comparison_id = (
                f"{result.comparison.baseline_run_id}-vs-{result.comparison.candidate_run_id}"
            )
            self._comparisons[comparison_id] = result
            return ComparisonManifest(
                comparison_id=comparison_id,
                baseline_run_id=result.comparison.baseline_run_id,
                candidate_run_id=result.comparison.candidate_run_id,
                comparison_dir=f"comparisons/{comparison_id}",
                created_at=result.summary.compared_at,
            )

        def get_comparison(self, comparison_id: str) -> RegressionResult:
            return self._comparisons[comparison_id]

        def list_comparisons(self, task_name: str | None = None) -> list[str]:
            return [
                comparison_id
                for comparison_id, result in self._comparisons.items()
                if task_name is None or result.comparison.task_name == task_name
            ]

    repository = _InMemoryComparisonRepository()
    assert repository.list_comparisons() == []
