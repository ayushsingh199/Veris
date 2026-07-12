"""Tests for ArtifactRunHistoryRepository."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.regression.conftest import make_summary, make_task, save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression.exceptions import BaselineNotFoundError, RunNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository


def _make_repo(tmp_path: Path) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    history_repo = ArtifactRunHistoryRepository(artifact_repo, labels_path=tmp_path / "labels.json")
    return artifact_repo, history_repo


def test_get_run_metadata_reflects_task_and_summary(tmp_path: Path) -> None:
    """get_run_metadata derives fields from the run's task and summary artifacts."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    save_run(artifact_repo, "run-1")

    metadata = history_repo.get_run_metadata("run-1")

    assert metadata.run_id == "run-1"
    assert metadata.task_name == "email_classification"
    assert metadata.model == "gpt-4o-mini"
    assert metadata.metric_values == {"accuracy": 0.9}
    assert metadata.artifact_dir.endswith("run-1")


def test_get_run_metadata_raises_for_unknown_run(tmp_path: Path) -> None:
    """get_run_metadata raises RunNotFoundError for a run with no artifacts."""
    _artifact_repo, history_repo = _make_repo(tmp_path)

    with pytest.raises(RunNotFoundError):
        history_repo.get_run_metadata("never-saved")


def test_list_run_ids_filters_by_task_name(tmp_path: Path) -> None:
    """list_run_ids only returns runs belonging to the requested task."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")
    save_run(artifact_repo, "run-3", task=make_task(task_name="other_task"))

    assert sorted(history_repo.list_run_ids("email_classification")) == ["run-1", "run-2"]
    assert history_repo.list_run_ids("other_task") == ["run-3"]


def test_get_latest_run_returns_most_recently_started(tmp_path: Path) -> None:
    """get_latest_run returns the run with the greatest started_at."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    now = datetime.now(UTC)
    save_run(
        artifact_repo, "run-1", summary=make_summary("run-1", started_at=now - timedelta(hours=2))
    )
    save_run(
        artifact_repo, "run-2", summary=make_summary("run-2", started_at=now - timedelta(hours=1))
    )

    latest = history_repo.get_latest_run("email_classification")

    assert latest.run_id == "run-2"


def test_get_latest_run_raises_when_no_runs_exist(tmp_path: Path) -> None:
    """get_latest_run raises RunNotFoundError when the task has no runs."""
    _artifact_repo, history_repo = _make_repo(tmp_path)

    with pytest.raises(RunNotFoundError):
        history_repo.get_latest_run("email_classification")


def test_label_run_and_get_run_by_label_round_trip(tmp_path: Path) -> None:
    """A labeled run can be looked up by that label."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    save_run(artifact_repo, "run-1")

    history_repo.label_run("run-1", "baseline")
    metadata = history_repo.get_run_by_label("email_classification", "baseline")

    assert metadata.run_id == "run-1"
    assert "baseline" in metadata.labels


def test_label_run_can_be_reassigned(tmp_path: Path) -> None:
    """Labeling a new run with an existing label reassigns it."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")

    history_repo.label_run("run-1", "baseline")
    history_repo.label_run("run-2", "baseline")

    metadata = history_repo.get_run_by_label("email_classification", "baseline")
    assert metadata.run_id == "run-2"


def test_label_run_raises_for_unknown_run(tmp_path: Path) -> None:
    """label_run raises RunNotFoundError for a run with no artifacts."""
    _artifact_repo, history_repo = _make_repo(tmp_path)

    with pytest.raises(RunNotFoundError):
        history_repo.label_run("never-saved", "baseline")


def test_get_run_by_label_raises_for_unknown_label(tmp_path: Path) -> None:
    """get_run_by_label raises BaselineNotFoundError when the label doesn't exist."""
    _artifact_repo, history_repo = _make_repo(tmp_path)

    with pytest.raises(BaselineNotFoundError):
        history_repo.get_run_by_label("email_classification", "no-such-label")


def test_get_run_by_label_raises_for_task_mismatch(tmp_path: Path) -> None:
    """get_run_by_label raises BaselineNotFoundError if the labeled run belongs to another task."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    history_repo.label_run("run-1", "baseline")

    with pytest.raises(BaselineNotFoundError):
        history_repo.get_run_by_label("different_task", "baseline")


def test_get_run_history_orders_runs_chronologically(tmp_path: Path) -> None:
    """get_run_history returns runs sorted oldest-to-newest."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    now = datetime.now(UTC)
    save_run(
        artifact_repo, "run-2", summary=make_summary("run-2", started_at=now - timedelta(hours=1))
    )
    save_run(
        artifact_repo, "run-1", summary=make_summary("run-1", started_at=now - timedelta(hours=2))
    )

    history = history_repo.get_run_history("email_classification")

    assert [run.run_id for run in history.runs] == ["run-1", "run-2"]


def test_list_run_ids_skips_runs_with_partial_artifacts(tmp_path: Path) -> None:
    """A run directory with a manifest but no metadata.json is skipped, not an error."""
    artifact_repo, history_repo = _make_repo(tmp_path)
    save_run(artifact_repo, "run-1")
    manifest = artifact_repo.load_manifest("run-1")
    (Path(manifest.artifact_dir) / "metadata.json").unlink()

    assert history_repo.list_run_ids("email_classification") == []


def test_get_run_history_empty_for_unknown_task(tmp_path: Path) -> None:
    """get_run_history returns an empty RunHistory for a task with no runs."""
    _artifact_repo, history_repo = _make_repo(tmp_path)

    history = history_repo.get_run_history("email_classification")

    assert len(history) == 0
