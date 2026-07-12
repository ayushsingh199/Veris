"""Tests for the Phase 5/6 legacy repository adapters backed by SQLiteRunStore."""

from __future__ import annotations

import pytest

from tests.storage.conftest import make_result, make_summary, make_task
from veris.evaluation.exceptions import EvaluationError
from veris.regression.exceptions import BaselineNotFoundError, RunNotFoundError
from veris.storage.legacy_adapters import (
    SQLiteEvaluationRepository,
    SQLiteRunHistoryRepository,
    SQLiteRunRepository,
)
from veris.storage.sqlite import SQLiteRunStore


def test_run_repository_round_trips_a_summary(store: SQLiteRunStore) -> None:
    """SQLiteRunRepository.save_run/get_run/list_runs round-trip a bare summary."""
    repo = SQLiteRunRepository(store)
    repo.save_run(make_summary("run-1"))

    assert repo.get_run("run-1").run_id == "run-1"
    assert repo.list_runs() == ["run-1"]


def test_run_repository_get_run_raises_evaluation_error(store: SQLiteRunStore) -> None:
    """SQLiteRunRepository.get_run raises EvaluationError, not a storage-specific type."""
    repo = SQLiteRunRepository(store)
    with pytest.raises(EvaluationError):
        repo.get_run("missing")


def test_evaluation_repository_round_trips_a_full_result(store: SQLiteRunStore) -> None:
    """SQLiteEvaluationRepository.save_evaluation/get_evaluation round-trip a full result."""
    repo = SQLiteEvaluationRepository(store)
    result = make_result("run-1")
    repo.save_evaluation(result)

    loaded = repo.get_evaluation("run-1")
    assert loaded.run_id == "run-1"
    assert len(loaded.predictions) == 2
    assert repo.list_evaluations() == ["run-1"]
    assert repo.list_evaluations(task_name="email_classification") == ["run-1"]
    assert repo.list_evaluations(task_name="other_task") == []


def test_evaluation_repository_get_evaluation_raises_evaluation_error(
    store: SQLiteRunStore,
) -> None:
    """SQLiteEvaluationRepository.get_evaluation raises EvaluationError for an unknown run."""
    repo = SQLiteEvaluationRepository(store)
    with pytest.raises(EvaluationError):
        repo.get_evaluation("missing")


def test_evaluation_repository_save_evaluation_raises_evaluation_error_on_duplicate(
    store: SQLiteRunStore,
) -> None:
    """Saving a duplicate run_id via the legacy interface raises EvaluationError."""
    repo = SQLiteEvaluationRepository(store)
    result = make_result("run-1")
    repo.save_evaluation(result)

    with pytest.raises(EvaluationError):
        repo.save_evaluation(result)


def test_run_history_repository_full_flow(store: SQLiteRunStore) -> None:
    """SQLiteRunHistoryRepository supports metadata, history, latest, and labeling."""
    repo = SQLiteRunHistoryRepository(store)
    store.save_run(make_result("run-1"))
    store.save_run(make_result("run-2"))

    assert set(repo.list_run_ids("email_classification")) == {"run-1", "run-2"}
    assert repo.get_run_metadata("run-1").run_id == "run-1"
    assert repo.get_latest_run("email_classification").run_id == "run-2"

    history = repo.get_run_history("email_classification")
    assert history.task_name == "email_classification"
    assert len(history) == 2

    repo.label_run("run-1", "baseline")
    assert repo.get_run_by_label("email_classification", "baseline").run_id == "run-1"


def test_run_history_repository_translates_not_found_errors(store: SQLiteRunStore) -> None:
    """SQLiteRunHistoryRepository raises regression-domain exceptions, not storage ones."""
    repo = SQLiteRunHistoryRepository(store)

    with pytest.raises(RunNotFoundError):
        repo.get_run_metadata("missing")
    with pytest.raises(RunNotFoundError):
        repo.get_latest_run("email_classification")
    with pytest.raises(RunNotFoundError):
        repo.label_run("missing", "baseline")
    with pytest.raises(BaselineNotFoundError):
        repo.get_run_by_label("email_classification", "unknown-label")


def test_run_history_repository_get_run_history_is_task_scoped(store: SQLiteRunStore) -> None:
    """get_run_history only includes runs for the requested task."""
    repo = SQLiteRunHistoryRepository(store)
    store.save_run(make_result("run-a", task=make_task(task_name="email_classification")))
    store.save_run(make_result("run-b", task=make_task(task_name="sql_generation")))

    history = repo.get_run_history("email_classification")
    assert [run.run_id for run in history.runs] == ["run-a"]
