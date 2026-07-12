"""Tests for SpecificRunStrategy."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.regression.conftest import make_task, save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression.baseline.specific_run import SpecificRunStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository


def _make_history_repo(
    tmp_path: Path,
) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    return artifact_repo, ArtifactRunHistoryRepository(
        artifact_repo, labels_path=tmp_path / "labels.json"
    )


def test_always_resolves_to_the_configured_run_id(tmp_path: Path) -> None:
    """resolve() ignores the candidate and always returns the configured run id."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")

    reference = SpecificRunStrategy(history_repo, "run-1").resolve(
        task_name="email_classification", candidate_run_id="run-2"
    )

    assert reference.resolved_run_id == "run-1"


def test_raises_when_run_does_not_exist(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError when the configured run has no artifacts."""
    _artifact_repo, history_repo = _make_history_repo(tmp_path)

    with pytest.raises(BaselineNotFoundError):
        SpecificRunStrategy(history_repo, "never-saved").resolve(
            task_name="email_classification", candidate_run_id="run-1"
        )


def test_raises_when_run_belongs_to_a_different_task(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError if the run belongs to a different task."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1", task=make_task(task_name="other_task"))

    with pytest.raises(BaselineNotFoundError):
        SpecificRunStrategy(history_repo, "run-1").resolve(
            task_name="email_classification", candidate_run_id="run-2"
        )
