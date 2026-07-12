"""Tests for BestAccuracyStrategy."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.regression.conftest import make_summary, save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.results import MetricResult
from veris.regression.baseline.best_accuracy import BestAccuracyStrategy
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository


def _make_history_repo(
    tmp_path: Path,
) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    return artifact_repo, ArtifactRunHistoryRepository(
        artifact_repo, labels_path=tmp_path / "labels.json"
    )


def test_resolves_the_run_with_the_highest_metric_value(tmp_path: Path) -> None:
    """resolve() picks the run with the best value for the configured metric."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(
        artifact_repo,
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="accuracy", value=0.7)]),
    )
    save_run(
        artifact_repo,
        "run-2",
        summary=make_summary("run-2", metrics=[MetricResult(metric_name="accuracy", value=0.95)]),
    )

    reference = BestAccuracyStrategy(history_repo).resolve(
        task_name="email_classification", candidate_run_id="run-3"
    )

    assert reference.resolved_run_id == "run-2"
    assert reference.details["metric_value"] == 0.95


def test_supports_a_custom_metric_name(tmp_path: Path) -> None:
    """resolve() maximizes whatever metric_name it was configured with."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(
        artifact_repo,
        "run-1",
        summary=make_summary(
            "run-1", metrics=[MetricResult(metric_name="category_accuracy", value=0.5)]
        ),
    )
    save_run(
        artifact_repo,
        "run-2",
        summary=make_summary(
            "run-2", metrics=[MetricResult(metric_name="category_accuracy", value=0.9)]
        ),
    )

    reference = BestAccuracyStrategy(history_repo, metric_name="category_accuracy").resolve(
        task_name="email_classification", candidate_run_id="run-3"
    )

    assert reference.resolved_run_id == "run-2"


def test_excludes_the_candidate_itself(tmp_path: Path) -> None:
    """resolve() never selects the candidate run as its own baseline."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(artifact_repo, "run-1")

    with pytest.raises(BaselineNotFoundError):
        BestAccuracyStrategy(history_repo).resolve(
            task_name="email_classification", candidate_run_id="run-1"
        )


def test_raises_when_no_run_reports_the_metric(tmp_path: Path) -> None:
    """resolve() raises BaselineNotFoundError when no candidate run has the metric."""
    artifact_repo, history_repo = _make_history_repo(tmp_path)
    save_run(
        artifact_repo,
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="latency", value=100.0)]),
    )

    with pytest.raises(BaselineNotFoundError):
        BestAccuracyStrategy(history_repo, metric_name="accuracy").resolve(
            task_name="email_classification", candidate_run_id="run-2"
        )
