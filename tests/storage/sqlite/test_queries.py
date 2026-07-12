"""Tests for `_RunQueries`: filtering, latest/best/baseline resolution, tag queries."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from tests.storage.conftest import make_result, make_summary, make_task
from veris.evaluation.results import MetricResult
from veris.storage.exceptions import RunNotFoundInStoreError
from veris.storage.sqlite import SQLiteRunStore


def _seed(store: SQLiteRunStore, run_id: str, **task_overrides: object) -> None:
    started = datetime.now(UTC) - timedelta(minutes=hash(run_id) % 100)
    task = make_task(**task_overrides)
    result = make_result(run_id, task=task, started_at=started)
    store.save_run(result)


def test_list_runs_filters_by_task_name(store: SQLiteRunStore) -> None:
    """list_runs(task_name=...) only returns matching runs."""
    _seed(store, "run-a", task_name="email_classification")
    _seed(store, "run-b", task_name="sql_generation")

    assert [r.run_id for r in store.list_runs("sql_generation")] == ["run-b"]
    assert {r.run_id for r in store.list_runs()} == {"run-a", "run-b"}


def test_query_runs_filters_by_provider_model_versions(store: SQLiteRunStore) -> None:
    """query_runs combines provider/model/prompt_version/dataset_version filters with AND."""
    _seed(store, "run-a", provider="mock", model="gpt-4o-mini", prompt_version="v1")
    _seed(store, "run-b", provider="openai", model="gpt-4o", prompt_version="v2")

    assert [r.run_id for r in store.query_runs(provider="mock")] == ["run-a"]
    assert [r.run_id for r in store.query_runs(model="gpt-4o")] == ["run-b"]
    assert [r.run_id for r in store.query_runs(prompt_version="v1", provider="mock")] == ["run-a"]
    assert store.query_runs(provider="mock", model="gpt-4o") == []


def test_query_runs_filters_by_dataset_version_and_tag(store: SQLiteRunStore) -> None:
    """query_runs filters by dataset_version and by tag."""
    _seed(store, "run-a", dataset_version="v1")
    store.save_run(make_result("run-b", task=make_task(dataset_version="v2")), tags=["candidate"])

    assert [r.run_id for r in store.query_runs(dataset_version="v1")] == ["run-a"]
    assert [r.run_id for r in store.query_runs(tag="candidate")] == ["run-b"]


def test_query_runs_filters_by_date_range(store: SQLiteRunStore) -> None:
    """query_runs honors started_after/started_before bounds."""
    early = datetime(2026, 1, 1, tzinfo=UTC)
    late = datetime(2026, 6, 1, tzinfo=UTC)
    store.save_run(make_result("run-early", started_at=early))
    store.save_run(make_result("run-late", started_at=late))

    results = store.query_runs(started_after=datetime(2026, 3, 1, tzinfo=UTC))
    assert [r.run_id for r in results] == ["run-late"]

    results = store.query_runs(started_before=datetime(2026, 3, 1, tzinfo=UTC))
    assert [r.run_id for r in results] == ["run-early"]


def test_get_latest_run_returns_most_recently_started(store: SQLiteRunStore) -> None:
    """get_latest_run picks the run with the greatest started_at."""
    store.save_run(make_result("run-old", started_at=datetime(2026, 1, 1, tzinfo=UTC)))
    store.save_run(make_result("run-new", started_at=datetime(2026, 2, 1, tzinfo=UTC)))

    assert store.get_latest_run("email_classification").run_id == "run-new"


def test_get_latest_run_raises_when_no_runs_exist(store: SQLiteRunStore) -> None:
    """get_latest_run raises RunNotFoundInStoreError when the task has no runs."""
    with pytest.raises(RunNotFoundInStoreError):
        store.get_latest_run("email_classification")


def test_get_best_run_picks_highest_metric_value(store: SQLiteRunStore) -> None:
    """get_best_run picks the run with the highest value for the given metric."""
    store.save_run(
        make_result(
            "run-low",
            summary=make_summary(
                "run-low", metrics=[MetricResult(metric_name="accuracy", value=0.5)]
            ),
        )
    )
    store.save_run(
        make_result(
            "run-high",
            summary=make_summary(
                "run-high", metrics=[MetricResult(metric_name="accuracy", value=0.95)]
            ),
        )
    )

    assert store.get_best_run("email_classification", "accuracy").run_id == "run-high"


def test_get_best_run_raises_when_no_run_has_metric(store: SQLiteRunStore) -> None:
    """get_best_run raises RunNotFoundInStoreError if no run computed that metric."""
    store.save_run(make_result("run-1"))
    with pytest.raises(RunNotFoundInStoreError):
        store.get_best_run("email_classification", "latency")


def test_get_baseline_run_returns_most_recent_tagged_run(store: SQLiteRunStore) -> None:
    """get_baseline_run resolves to the most recent run carrying the tag."""
    store.save_run(
        make_result("run-old-baseline", started_at=datetime(2026, 1, 1, tzinfo=UTC)),
        tags=["baseline"],
    )
    store.save_run(
        make_result("run-new-baseline", started_at=datetime(2026, 2, 1, tzinfo=UTC)),
        tags=["baseline"],
    )

    assert store.get_baseline_run("email_classification", "baseline").run_id == "run-new-baseline"


def test_get_baseline_run_raises_when_tag_missing(store: SQLiteRunStore) -> None:
    """get_baseline_run raises RunNotFoundInStoreError if no run carries the tag."""
    store.save_run(make_result("run-1"))
    with pytest.raises(RunNotFoundInStoreError):
        store.get_baseline_run("email_classification", "baseline")


def test_get_runs_by_tag_filters_by_task(store: SQLiteRunStore) -> None:
    """get_runs_by_tag can additionally filter by task_name."""
    store.save_run(
        make_result("run-a", task=make_task(task_name="email_classification")),
        tags=["candidate"],
    )
    store.save_run(
        make_result("run-b", task=make_task(task_name="sql_generation")), tags=["candidate"]
    )

    assert [r.run_id for r in store.get_runs_by_tag("candidate", task_name="sql_generation")] == [
        "run-b"
    ]
    assert {r.run_id for r in store.get_runs_by_tag("candidate")} == {"run-a", "run-b"}
