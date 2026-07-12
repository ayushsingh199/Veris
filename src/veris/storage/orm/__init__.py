"""SQLAlchemy ORM models for the persistent storage layer.

Eight normalized tables, split across two files by subject: `runs.py`
holds everything describing one persisted run (runs, tasks, metrics,
predictions, artifacts, run_tags); `comparisons.py` holds everything
describing one persisted regression comparison (comparisons, rule_results).
"""

from __future__ import annotations

from veris.storage.orm.base import MIGRATION_VERSION, SCHEMA_VERSION, Base
from veris.storage.orm.comparisons import ComparisonRow, RuleResultRow
from veris.storage.orm.runs import ArtifactRow, MetricRow, PredictionRow, RunRow, RunTagRow, TaskRow

__all__ = [
    "MIGRATION_VERSION",
    "SCHEMA_VERSION",
    "ArtifactRow",
    "Base",
    "ComparisonRow",
    "MetricRow",
    "PredictionRow",
    "RuleResultRow",
    "RunRow",
    "RunTagRow",
    "TaskRow",
]
