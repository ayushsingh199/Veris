"""Shared fixtures and builders for notification platform tests."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from tests.storage.conftest import make_regression_result
from veris.notifications.drift.models import DriftResult
from veris.notifications.models import NotificationMessage
from veris.regression.models import RunMetadata

__all__ = ["make_drift_result", "make_message", "make_regression_result", "make_run_metadata"]


def make_run_metadata(
    run_id: str = "run-1",
    *,
    task_name: str = "email_classification",
    metric_values: dict[str, float] | None = None,
    started_at: datetime | None = None,
) -> RunMetadata:
    """Build a minimal valid RunMetadata for notification tests."""
    now = started_at or datetime.now(UTC)
    return RunMetadata(
        run_id=run_id,
        task_name=task_name,
        model="gpt-4o-mini",
        provider="mock",
        started_at=now,
        completed_at=now,
        total_records=10,
        successful_predictions=10,
        failed_predictions=0,
        metric_values=metric_values if metric_values is not None else {"accuracy": 0.9},
        artifact_dir="x",
    )


def make_drift_result(
    *,
    metric_name: str = "accuracy",
    task_name: str = "email_classification",
    trend: str = "degrading",
    is_degrading: bool = True,
    percent_change: float | None = -0.1,
    recent_average: float = 0.8,
    previous_average: float = 0.9,
    window_size: int = 5,
    data_points: int = 10,
) -> DriftResult:
    """Build a minimal valid DriftResult for notification tests."""
    return DriftResult(
        metric_name=metric_name,
        task_name=task_name,
        window_size=window_size,
        recent_average=recent_average,
        previous_average=previous_average,
        percent_change=percent_change,
        trend=trend,
        is_degrading=is_degrading,
        data_points=data_points,
        evaluated_at=datetime.now(UTC),
    )


def make_message(
    *,
    title: str = "Test Notification",
    body: str = "test body",
    severity: str = "WARNING",
    metadata: dict[str, Any] | None = None,
) -> NotificationMessage:
    """Build a minimal valid NotificationMessage for notification tests."""
    return NotificationMessage(
        title=title,
        body=body,
        severity=severity,
        metadata=metadata or {},
        created_at=datetime.now(UTC),
    )
