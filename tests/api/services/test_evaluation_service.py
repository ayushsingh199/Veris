"""Tests for `EvaluationService`, against a real `EvaluationRunner` running a fake task."""

from __future__ import annotations

import pytest

from tests.pipeline.conftest import make_task
from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.services.evaluation_service import EvaluationService
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.storage.exceptions import RunNotFoundInStoreError
from veris.storage.sqlite import SQLiteRunStore


async def test_run_evaluation_returns_a_full_result(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """run_evaluation executes the task and returns its EvaluationResult."""
    service = EvaluationService(evaluation_runner, run_store=None)
    result = await service.run_evaluation(make_task())
    assert result.summary.task_name == "pipeline_fake_task"
    assert result.summary.total_records > 0


async def test_persist_is_a_noop_without_a_store(
    evaluation_runner: EvaluationRunner, artifact_repository: FileSystemArtifactRepository
) -> None:
    """persist() silently does nothing when no RunStore is configured."""
    service = EvaluationService(evaluation_runner, run_store=None)
    result = await service.run_evaluation(make_task())
    service.persist(result)  # must not raise


async def test_persist_saves_to_the_configured_store(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
) -> None:
    """persist() saves the result so it can later be retrieved by run id."""
    service = EvaluationService(evaluation_runner, run_store=store)
    result = await service.run_evaluation(make_task())

    service.persist(result)

    assert store.get_run(result.run_id).run_id == result.run_id


def test_get_evaluation_raises_service_unavailable_without_a_store() -> None:
    """get_evaluation raises ServiceUnavailableAPIError when no RunStore is configured."""
    service = EvaluationService(EvaluationRunner(), run_store=None)
    with pytest.raises(ServiceUnavailableAPIError):
        service.get_evaluation("run-1")


def test_get_evaluation_raises_not_found_for_unknown_run(store: SQLiteRunStore) -> None:
    """get_evaluation raises RunNotFoundInStoreError for an unpersisted run id."""
    service = EvaluationService(EvaluationRunner(), run_store=store)
    with pytest.raises(RunNotFoundInStoreError):
        service.get_evaluation("does-not-exist")
