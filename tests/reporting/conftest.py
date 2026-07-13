"""Shared fixtures for reporting tests.

Reuses the domain-model builders from `tests.storage.conftest` (they build
plain `EvaluationResult`/`RegressionResult`/`RunMetadata` objects with no
storage dependency) rather than duplicating them.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.storage.conftest import (
    make_prediction,
    make_regression_result,
    make_result,
    make_summary,
    make_task,
)
from veris.regression.models import RunMetadata

__all__ = [
    "make_history",
    "make_prediction",
    "make_regression_result",
    "make_result",
    "make_summary",
    "make_task",
]


def make_history(count: int = 5, *, metric_name: str = "accuracy") -> list[RunMetadata]:
    """Build a chronologically ordered list of `RunMetadata` for trend/timeline tests.

    Args:
        count: How many runs to generate.
        metric_name: The metric to populate with an increasing value per run.

    Returns:
        `count` runs, oldest to newest, each with an increasing `metric_name` value.
    """
    now = datetime.now(UTC)
    return [
        RunMetadata(
            run_id=f"run-{i}",
            task_name="email_classification",
            model="gpt-4o-mini",
            provider="mock",
            started_at=now - timedelta(days=count - i),
            completed_at=now - timedelta(days=count - i) + timedelta(seconds=10),
            total_records=10,
            successful_predictions=10 if i % 2 == 0 else 9,
            failed_predictions=0 if i % 2 == 0 else 1,
            metric_values={metric_name: 0.5 + i * 0.05},
            artifact_dir="x",
            schema_version=1,
            migration_version=1,
            created_at=now,
            updated_at=now,
        )
        for i in range(count)
    ]
