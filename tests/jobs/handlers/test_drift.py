"""Tests for the drift job handler."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.storage.conftest import make_result, make_summary, make_task
from veris.evaluation.results import MetricResult
from veris.jobs.handlers import drift as drift_handler
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dispatcher import NotificationDispatcher
from veris.storage import create_default_run_store


def _seed_degrading_latency(database_url: str, task_name: str) -> None:
    """Persist 6 runs with a clearly degrading latency trend (100ms -> 200ms)."""
    store = create_default_run_store(database_url)
    base = datetime(2026, 1, 1, tzinfo=UTC)
    task = make_task(task_name=task_name)
    for index, latency in enumerate([100.0, 100.0, 100.0, 200.0, 200.0, 200.0]):
        summary = make_summary(
            f"run-{index}",
            task_name=task_name,
            metrics=[MetricResult(metric_name="latency", value=latency)],
            started_at=base + timedelta(hours=index),
        )
        store.save_run(make_result(f"run-{index}", task=task, summary=summary))


async def test_run_drift_job_detects_and_notifies_on_degrading_latency(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A clearly degrading metric is reported and dispatched."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    _seed_degrading_latency(database_url, "drift_task")

    channel = MockChannel()
    monkeypatch.setattr(
        drift_handler, "create_default_dispatcher", lambda: NotificationDispatcher([channel])
    )

    outcome = await drift_handler.run_drift_job(
        {"task_name": "drift_task", "database_url": database_url, "metrics": ["latency"]}
    )

    assert outcome["degrading_metrics"] == ["latency"]
    assert len(channel.sent) == 1


async def test_run_drift_job_reports_no_degradation_without_notifying(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A task with insufficient history reports no degrading metrics and sends nothing."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"

    channel = MockChannel()
    monkeypatch.setattr(
        drift_handler, "create_default_dispatcher", lambda: NotificationDispatcher([channel])
    )

    outcome = await drift_handler.run_drift_job(
        {"task_name": "nonexistent_task", "database_url": database_url, "metrics": ["latency"]}
    )

    assert outcome["degrading_metrics"] == []
    assert channel.sent == []


async def test_run_drift_job_defaults_metrics_to_accuracy_latency_cost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Without an explicit metrics list, the default trio is analyzed."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    monkeypatch.setattr(
        drift_handler,
        "create_default_dispatcher",
        lambda: NotificationDispatcher([MockChannel()]),
    )

    outcome = await drift_handler.run_drift_job(
        {"task_name": "nonexistent_task", "database_url": database_url}
    )

    assert outcome["analyzed_metrics"] == ["accuracy", "latency", "cost"]


async def test_run_drift_job_raises_key_error_without_a_task_name() -> None:
    """A payload missing task_name raises KeyError."""
    with pytest.raises(KeyError):
        await drift_handler.run_drift_job({})
