"""Integration tests for RegressionEngine: orchestration, failure isolation."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.regression.conftest import make_prediction, make_summary, save_run
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.results import MetricResult
from veris.regression.baseline.specific_run import SpecificRunStrategy
from veris.regression.diff import DiffEngine
from veris.regression.engine import RegressionEngine
from veris.regression.exceptions import BaselineNotFoundError
from veris.regression.history import ArtifactRunHistoryRepository
from veris.regression.reports import RuleResult
from veris.regression.results import RunComparison
from veris.regression.rules.accuracy_drop import AccuracyDropRule
from veris.regression.rules.base import RegressionRule


def _make_engine(
    tmp_path: Path, rules: list[RegressionRule]
) -> tuple[FileSystemArtifactRepository, ArtifactRunHistoryRepository, RegressionEngine]:
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    history_repo = ArtifactRunHistoryRepository(artifact_repo, labels_path=tmp_path / "labels.json")
    engine = RegressionEngine(
        artifact_repository=artifact_repo,
        baseline_strategy=SpecificRunStrategy(history_repo, "run-1"),
        rules=rules,
    )
    return artifact_repo, history_repo, engine


class _AlwaysFailsRule(RegressionRule):
    """A rule that always raises, to test failure isolation."""

    name = "always_fails"

    def evaluate(self, comparison: RunComparison) -> RuleResult:
        raise RuntimeError("simulated rule bug")


def test_compare_produces_full_result(tmp_path: Path) -> None:
    """compare() resolves the baseline, diffs, runs rules, and produces a RegressionResult."""
    artifact_repo, _history_repo, engine = _make_engine(tmp_path, [AccuracyDropRule()])
    save_run(
        artifact_repo,
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="accuracy", value=0.9)]),
    )
    save_run(
        artifact_repo,
        "run-2",
        summary=make_summary("run-2", metrics=[MetricResult(metric_name="accuracy", value=0.9)]),
    )

    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert result.comparison.baseline_run_id == "run-1"
    assert result.comparison.candidate_run_id == "run-2"
    assert result.summary.overall_severity == "PASS"
    assert len(result.rule_results) == 1


def test_compare_flags_a_regression(tmp_path: Path) -> None:
    """compare() reports CRITICAL severity when a rule's threshold is exceeded."""
    artifact_repo, _history_repo, engine = _make_engine(tmp_path, [AccuracyDropRule()])
    save_run(
        artifact_repo,
        "run-1",
        summary=make_summary("run-1", metrics=[MetricResult(metric_name="accuracy", value=0.95)]),
    )
    save_run(
        artifact_repo,
        "run-2",
        summary=make_summary("run-2", metrics=[MetricResult(metric_name="accuracy", value=0.5)]),
    )

    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert result.summary.overall_severity == "CRITICAL"
    assert result.summary.rules_failed == 1
    assert result.summary.rules_passed == 0


def test_compare_propagates_baseline_resolution_failure(tmp_path: Path) -> None:
    """compare() raises BaselineNotFoundError when the baseline strategy can't resolve."""
    artifact_repo, _history_repo, engine = _make_engine(tmp_path, [AccuracyDropRule()])
    save_run(artifact_repo, "run-2")  # "run-1" (the configured baseline) never saved

    with pytest.raises(BaselineNotFoundError):
        engine.compare(task_name="email_classification", candidate_run_id="run-2")


def test_compare_isolates_a_failing_rule(tmp_path: Path) -> None:
    """A rule that raises is skipped, logged, and does not abort the comparison."""
    artifact_repo, _history_repo, engine = _make_engine(
        tmp_path, [AccuracyDropRule(), _AlwaysFailsRule()]
    )
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")

    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert len(result.rule_results) == 1
    assert result.rule_results[0].rule_name == "accuracy_drop"


def test_compare_with_no_rules_still_produces_a_result(tmp_path: Path) -> None:
    """compare() with an empty rule list produces a PASS summary with zero rules."""
    artifact_repo, _history_repo, engine = _make_engine(tmp_path, [])
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")

    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert result.summary.overall_severity == "PASS"
    assert result.summary.rules_passed == 0
    assert result.summary.rules_failed == 0


def test_compare_uses_injected_diff_engine(tmp_path: Path) -> None:
    """A custom DiffEngine passed via constructor is used instead of the default."""
    artifact_repo = FileSystemArtifactRepository(tmp_path / "artifacts")
    history_repo = ArtifactRunHistoryRepository(artifact_repo, labels_path=tmp_path / "labels.json")
    save_run(artifact_repo, "run-1")
    save_run(artifact_repo, "run-2")

    engine = RegressionEngine(
        artifact_repository=artifact_repo,
        baseline_strategy=SpecificRunStrategy(history_repo, "run-1"),
        rules=[],
        diff_engine=DiffEngine(),
    )

    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert result.comparison.candidate_run_id == "run-2"


def test_compare_handles_predictions_with_new_failures(tmp_path: Path) -> None:
    """compare() correctly threads prediction-level failures into the comparison."""
    artifact_repo, _history_repo, engine = _make_engine(tmp_path, [])
    save_run(artifact_repo, "run-1", predictions=[make_prediction("rec-1")])
    save_run(artifact_repo, "run-2", predictions=[make_prediction("rec-1", error="broke")])

    result = engine.compare(task_name="email_classification", candidate_run_id="run-2")

    assert result.comparison.new_failures == ["rec-1"]
    assert result.summary.overall_regression_score == 1.0
