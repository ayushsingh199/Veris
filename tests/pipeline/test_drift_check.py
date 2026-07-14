"""Tests for the `veris.pipeline.drift_check` CLI entrypoint."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.storage.conftest import make_result, make_summary, make_task
from veris.evaluation.results import MetricResult
from veris.notifications.channels.mock import MockChannel
from veris.notifications.dispatcher import NotificationDispatcher
from veris.pipeline import drift_check
from veris.storage import create_default_run_store


def _seed_latency_history(database_url: str, task_name: str) -> None:
    """Persist 6 runs: a clearly degrading latency trend (100ms -> 200ms) and flat accuracy."""
    store = create_default_run_store(database_url)
    base = datetime(2026, 1, 1, tzinfo=UTC)
    latencies = [100.0, 100.0, 100.0, 200.0, 200.0, 200.0]
    task = make_task(task_name=task_name)
    for index, latency in enumerate(latencies):
        summary = make_summary(
            f"run-{index}",
            task_name=task_name,
            metrics=[
                MetricResult(metric_name="latency", value=latency),
                MetricResult(metric_name="accuracy", value=0.9),
            ],
            started_at=base + timedelta(hours=index),
        )
        store.save_run(make_result(f"run-{index}", task=task, summary=summary))


def test_build_arg_parser_requires_task_name_and_database_url() -> None:
    """Both --task-name and --database-url are required."""
    with pytest.raises(SystemExit):
        drift_check.build_arg_parser().parse_args([])


def test_build_arg_parser_metric_is_repeatable() -> None:
    """--metric can be given multiple times."""
    args = drift_check.build_arg_parser().parse_args(
        [
            "--task-name",
            "t",
            "--database-url",
            "sqlite:///:memory:",
            "--metric",
            "accuracy",
            "--metric",
            "cost",
        ]
    )
    assert args.metrics == ["accuracy", "cost"]


async def test_check_drift_detects_degrading_latency_and_notifies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A clearly degrading latency trend is detected and dispatched."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    _seed_latency_history(database_url, "drift_task")

    channel = MockChannel()
    monkeypatch.setattr(
        drift_check, "create_default_dispatcher", lambda: NotificationDispatcher([channel])
    )

    any_degrading = await drift_check._check_drift(
        task_name="drift_task", database_url=database_url, metrics=["latency"]
    )

    assert any_degrading is True
    assert len(channel.sent) == 1
    assert "latency" in channel.sent[0].title.lower() or "latency" in channel.sent[0].body.lower()


async def test_check_drift_skips_a_stable_metric_without_notifying(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A metric with enough history but no degradation is analyzed but not dispatched."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    _seed_latency_history(database_url, "drift_task")

    channel = MockChannel()
    monkeypatch.setattr(
        drift_check, "create_default_dispatcher", lambda: NotificationDispatcher([channel])
    )

    any_degrading = await drift_check._check_drift(
        task_name="drift_task", database_url=database_url, metrics=["accuracy"]
    )

    assert any_degrading is False
    assert channel.sent == []


async def test_check_drift_returns_false_with_insufficient_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A metric with fewer than 2 data points is skipped, not treated as degrading."""
    database_url = f"sqlite:///{tmp_path / 'veris.db'}"
    channel = MockChannel()
    monkeypatch.setattr(
        drift_check, "create_default_dispatcher", lambda: NotificationDispatcher([channel])
    )

    any_degrading = await drift_check._check_drift(
        task_name="nonexistent_task", database_url=database_url, metrics=["accuracy"]
    )

    assert any_degrading is False
    assert channel.sent == []


def test_main_never_fails_the_workflow_even_on_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """main() always returns 0 (drift monitoring is informational, not gating)."""

    async def _boom(task_name: str, database_url: str, metrics: list[str]) -> bool:
        raise RuntimeError("boom")

    monkeypatch.setattr(drift_check, "_check_drift", _boom)
    exit_code = drift_check.main(["--task-name", "t", "--database-url", "sqlite:///:memory:"])
    assert exit_code == 0


def test_main_returns_zero_on_success(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """main() prints a summary line and returns 0."""

    async def _fake_check(task_name: str, database_url: str, metrics: list[str]) -> bool:
        return True

    monkeypatch.setattr(drift_check, "_check_drift", _fake_check)
    exit_code = drift_check.main(["--task-name", "t", "--database-url", "sqlite:///:memory:"])
    assert exit_code == 0
    assert "Drift detected for task=t" in capsys.readouterr().out
