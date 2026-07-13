"""Tests for `ReportBuilder.build()` end-to-end orchestration."""

from __future__ import annotations

from datetime import UTC, datetime

from tests.reporting.conftest import make_history, make_regression_result, make_result
from veris.evaluation.results import ArtifactManifest
from veris.reporting.builder import ReportBuilder
from veris.reporting.models import ReportRequest


def test_build_minimal_request_populates_always_present_sections() -> None:
    """A bare ReportRequest still produces overview/metrics/predictions/run_metadata."""
    request = ReportRequest(result=make_result("run-1"))
    view_model = ReportBuilder().build(request)

    assert view_model.overview.run_id == "run-1"
    assert view_model.metrics.rows
    assert view_model.predictions.total_available == 2
    assert view_model.run_metadata.run_id == "run-1"
    assert view_model.regression is None
    assert view_model.rule_results is None
    assert view_model.artifacts is None
    assert view_model.timeline is None
    assert view_model.storage_metadata is None
    assert view_model.charts.charts == {}


def test_build_full_request_populates_every_optional_section() -> None:
    """A fully populated ReportRequest fills in every optional section too."""
    history = make_history(5)
    manifest = ArtifactManifest(
        run_id="run-5",
        artifact_dir="/artifacts/run-5",
        files={"predictions": "predictions.json"},
        created_at=datetime.now(UTC),
    )
    regression = make_regression_result(baseline_run_id="run-4", candidate_run_id="run-5")
    request = ReportRequest(
        result=make_result("run-5"),
        regression=regression,
        run_metadata=history[-1],
        artifact_manifest=manifest,
        history=history,
        comparison_history=[regression.summary],
    )
    view_model = ReportBuilder().build(request)

    assert view_model.regression is not None
    assert view_model.rule_results is not None
    assert view_model.artifacts is not None
    assert view_model.timeline is not None
    assert view_model.storage_metadata is not None
    assert view_model.charts.charts  # at least one chart rendered
