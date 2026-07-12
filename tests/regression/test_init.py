"""Tests for the regression package's composition-root factory."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.regression.conftest import save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.regression import create_default_regression_engine


def test_create_default_regression_engine_wires_dependencies_and_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The factory wires PreviousRunStrategy and all five default rules, and can compare runs."""
    monkeypatch.chdir(tmp_path)
    artifact_repo = FileSystemArtifactRepository("artifacts")
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")

    engine = create_default_regression_engine(artifact_repo)
    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert result.summary.candidate_run_id == "run-2"
    assert len(result.rule_results) == 5
