"""Tests for PreviousRunStrategy."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.regression.conftest import make_summary, save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression.baseline.previous_run import PreviousRunStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository


def _make_history_repo(
    tmp_path: Path,
) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    return artifact_repo, ArtifactRunHistoryRepository(
        artifact_repo, labels_path=tmp_path / "labels.json"
    )


def test_resolves_the_immediately_preceding_run(tmp_path: Path) -> None:
    """resolve() returns the run started just before the candidate."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    now = datetime.now(UTC)
    save_run(
        artifact_repo, "run-1", summary=make_summary("run-1", started_at=now - timedelta(hours=2))
    )
    save_run(
        artifact_repo, "run-2", summary=make_summary("run-2", started_at=now - timedelta(hours=1))
    )
    save_run(artifact_repo, "run-3", summary=make_summary("run-3", started_at=now))

    reference = PreviousRunStrategy(history_repo).resolve(
        task_name="email_classification", candidate_run_id="run-3"
    )

    assert reference.resolved_run_id == "run-2"
    assert reference.strategy_name == "previous_run"


def test_raises_when_candidate_is_the_oldest_run(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError when nothing precedes the candidate."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")

    with pytest.raises(BaselineNotFoundError):
        PreviousRunStrategy(history_repo).resolve(
            task_name="email_classification", candidate_run_id="run-1"
        )


def test_raises_when_candidate_not_in_history(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError when the candidate isn't in the task's history."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")

    with pytest.raises(BaselineNotFoundError):
        PreviousRunStrategy(history_repo).resolve(
            task_name="email_classification", candidate_run_id="never-saved"
        )
