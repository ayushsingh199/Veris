"""Tests for FileSystemArtifactRepository."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from veris.evaluation.artifacts import FileSystemArtifactRepository
from veris.evaluation.exceptions import ArtifactNotFoundError
from veris.evaluation.models import EvaluationTask, PredictionRecord
from veris.evaluation.results import EvaluationResult, EvaluationSummary, MetricResult


def _make_result(run_id: str = "run-1") -> EvaluationResult:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    task = EvaluationTask(
        task_name="email_classification", description="d", model="test-model", metrics=["accuracy"]
    )
    prediction = PredictionRecord(
        record_id="rec-1",
        input={"text": "hello"},
        expected_output={"label": "a"},
        actual_output={"label": "a"},
        timestamp=now,
    )
    summary = EvaluationSummary(
        run_id=run_id,
        task_name="email_classification",
        total_records=1,
        successful_predictions=1,
        failed_predictions=0,
        metrics=[MetricResult(metric_name="accuracy", value=1.0)],
        started_at=now,
        completed_at=now,
        duration_seconds=1.5,
    )
    return EvaluationResult(
        run_id=run_id,
        task=task,
        predictions=[prediction],
        summary=summary,
        log_lines=["line 1", "line 2"],
    )


def test_save_writes_all_expected_files(tmp_path: Path) -> None:
    """save() writes predictions.json, metrics.json, summary.json, metadata.json, logs.txt."""
    repository = FileSystemArtifactRepository(tmp_path)
    result = _make_result()

    manifest = repository.save(result)

    run_dir = tmp_path / result.run_id
    for filename in [
        "predictions.json",
        "metrics.json",
        "summary.json",
        "metadata.json",
        "logs.txt",
        "manifest.json",
    ]:
        assert (run_dir / filename).is_file(), f"missing {filename}"
    assert manifest.run_id == result.run_id
    assert manifest.artifact_dir == str(run_dir)


def test_save_predictions_json_content(tmp_path: Path) -> None:
    """predictions.json contains the serialized prediction records."""
    repository = FileSystemArtifactRepository(tmp_path)
    result = _make_result()

    repository.save(result)

    data = json.loads((tmp_path / result.run_id / "predictions.json").read_text())
    assert data[0]["record_id"] == "rec-1"
    assert data[0]["actual_output"] == {"label": "a"}


def test_save_logs_txt_contains_log_lines(tmp_path: Path) -> None:
    """logs.txt contains every log line, one per line."""
    repository = FileSystemArtifactRepository(tmp_path)
    result = _make_result()

    repository.save(result)

    content = (tmp_path / result.run_id / "logs.txt").read_text()
    assert "line 1" in content
    assert "line 2" in content


def test_load_manifest_round_trips(tmp_path: Path) -> None:
    """load_manifest() returns the same manifest that save() produced."""
    repository = FileSystemArtifactRepository(tmp_path)
    result = _make_result()
    saved_manifest = repository.save(result)

    loaded_manifest = repository.load_manifest(result.run_id)

    assert loaded_manifest.run_id == saved_manifest.run_id
    assert loaded_manifest.files == saved_manifest.files


def test_load_manifest_raises_for_unknown_run(tmp_path: Path) -> None:
    """load_manifest() raises ArtifactNotFoundError for an unsaved run id."""
    repository = FileSystemArtifactRepository(tmp_path)

    with pytest.raises(ArtifactNotFoundError):
        repository.load_manifest("never-saved")


def test_save_propagates_os_error(tmp_path: Path) -> None:
    """A filesystem failure while writing artifacts is logged and re-raised."""
    blocking_file = tmp_path / "blocked"
    blocking_file.write_text("this is a file, not a directory", encoding="utf-8")
    # Using the file itself as the run's directory forces mkdir() to fail.
    repository = FileSystemArtifactRepository(blocking_file)
    result = _make_result()

    with pytest.raises(OSError):
        repository.save(result)


def test_save_creates_base_dir_if_missing(tmp_path: Path) -> None:
    """save() creates the base artifacts directory if it doesn't already exist."""
    base_dir = tmp_path / "does" / "not" / "exist"
    repository = FileSystemArtifactRepository(base_dir)
    result = _make_result()

    repository.save(result)

    assert (base_dir / result.run_id / "manifest.json").is_file()
