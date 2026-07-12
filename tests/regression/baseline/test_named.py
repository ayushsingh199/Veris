"""Tests for NamedBaselineStrategy."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.regression.conftest import save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression.baseline.named import NamedBaselineStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository


def _make_history_repo(
    tmp_path: Path,
) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    return artifact_repo, ArtifactRunHistoryRepository(
        artifact_repo, labels_path=tmp_path / "labels.json"
    )


def test_resolves_the_labeled_run(tmp_path: Path) -> None:
    """resolve() returns whichever run currently holds the configured label."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    history_repo.label_run("run-1", "production-baseline")

    reference = NamedBaselineStrategy(history_repo, "production-baseline").resolve(
        task_name="email_classification", candidate_run_id="run-2"
    )

    assert reference.resolved_run_id == "run-1"
    assert reference.details == {"label": "production-baseline"}


def test_reflects_label_reassignment(tmp_path: Path) -> None:
    """resolve() reflects the current label assignment, even after reassignment."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")
    history_repo.label_run("run-1", "baseline")
    history_repo.label_run("run-2", "baseline")

    reference = NamedBaselineStrategy(history_repo, "baseline").resolve(
        task_name="email_classification", candidate_run_id="run-3"
    )

    assert reference.resolved_run_id == "run-2"


def test_raises_for_unknown_label(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError when the label was never assigned."""
    _artifact_repo, history_repo = _make_history_repo(tmp_path)

    with pytest.raises(BaselineNotFoundError):
        NamedBaselineStrategy(history_repo, "no-such-label").resolve(
            task_name="email_classification", candidate_run_id="run-1"
        )
