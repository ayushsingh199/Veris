"""Tests for LatestSuccessfulRunStrategy."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.regression.conftest import make_summary, save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression.baseline.latest_successful import LatestSuccessfulRunStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository


def _make_history_repo(
    tmp_path: Path,
) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    return artifact_repo, ArtifactRunHistoryRepository(
        artifact_repo, labels_path=tmp_path / "labels.json"
    )


def test_skips_runs_with_failures(tmp_path: Path) -> None:
    """resolve() skips a more recent run that had failures, in favor of an older clean run."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    now = datetime.now(UTC)
    save_run(
        artifact_repo,
        "run-1",
        summary=make_summary("run-1", started_at=now - timedelta(hours=2), successful=2, failed=0),
    )
    save_run(
        artifact_repo,
        "run-2",
        summary=make_summary("run-2", started_at=now - timedelta(hours=1), successful=1, failed=1),
    )

    reference = LatestSuccessfulRunStrategy(history_repo).resolve(
        task_name="email_classification", candidate_run_id="run-3"
    )

    assert reference.resolved_run_id == "run-1"


def test_picks_the_most_recent_among_successful_runs(tmp_path: Path) -> None:
    """resolve() picks the newest of the successful runs, not just any successful run."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    now = datetime.now(UTC)
    save_run(
        artifact_repo, "run-1", summary=make_summary("run-1", started_at=now - timedelta(hours=2))
    )
    save_run(
        artifact_repo, "run-2", summary=make_summary("run-2", started_at=now - timedelta(hours=1))
    )

    reference = LatestSuccessfulRunStrategy(history_repo).resolve(
        task_name="email_classification", candidate_run_id="run-3"
    )

    assert reference.resolved_run_id == "run-2"


def test_excludes_the_candidate_itself(tmp_path: Path) -> None:
    """resolve() never selects the candidate run as its own baseline."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")

    with pytest.raises(BaselineNotFoundError):
        LatestSuccessfulRunStrategy(history_repo).resolve(
            task_name="email_classification", candidate_run_id="run-1"
        )


def test_raises_when_no_successful_run_exists(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError when every run had failures."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1", summary=make_summary("run-1", successful=1, failed=1))

    with pytest.raises(BaselineNotFoundError):
        LatestSuccessfulRunStrategy(history_repo).resolve(
            task_name="email_classification", candidate_run_id="run-2"
        )
