"""Tests for the ORM row <-> Pydantic model conversion functions."""

from __future__ import annotations

from datetime import UTC, datetime

from tests.storage.conftest import make_regression_result
from veris.storage.comparison_mappers import (
    comparison_row_to_manifest,
    comparison_row_to_result,
    regression_result_to_row,
)
from veris.storage.mappers import run_row_to_manifest, run_row_to_metadata
from veris.storage.orm.runs import MetricRow, RunRow
from veris.storage.row_builders import build_run_row


def _run_row_for_metadata() -> RunRow:
    now = datetime.now(UTC)
    row = RunRow(
        run_id="run-1",
        task_name="email_classification",
        model="gpt-4o-mini",
        provider="mock",
        prompt_version="v1",
        dataset_version="v1",
        total_records=2,
        successful_predictions=2,
        failed_predictions=0,
        started_at=now,
        completed_at=now,
        duration_seconds=1.0,
        schema_version=1,
        migration_version=1,
        created_at=now,
        updated_at=now,
    )
    row.metrics = [MetricRow(metric_name="accuracy", value=0.9, details={})]
    return row


def test_run_row_to_metadata_defaults_missing_model_and_provider() -> None:
    """A summary-only row (model/provider unset) still produces a valid RunMetadata."""
    now = datetime.now(UTC)
    row = RunRow(
        run_id="run-1",
        task_name="t",
        total_records=1,
        successful_predictions=1,
        failed_predictions=0,
        started_at=now,
        completed_at=now,
        duration_seconds=1.0,
        schema_version=1,
        migration_version=1,
        created_at=now,
        updated_at=now,
    )
    row.metrics = []
    metadata = run_row_to_metadata(row, tags=[])
    assert metadata.model == "unknown"
    assert metadata.provider == "unknown"


def test_run_row_to_metadata_includes_metric_values_and_tags() -> None:
    """run_row_to_metadata flattens metric rows and includes the given tags."""
    metadata = run_row_to_metadata(_run_row_for_metadata(), tags=["baseline"])
    assert metadata.metric_values == {"accuracy": 0.9}
    assert metadata.labels == ["baseline"]


def test_run_row_to_manifest_falls_back_when_no_artifact() -> None:
    """run_row_to_manifest returns an empty files dict when no ArtifactRow exists."""
    manifest = run_row_to_manifest(_run_row_for_metadata(), artifact=None)
    assert manifest.files == {}
    assert manifest.run_id == "run-1"


def test_build_run_row_stamps_schema_and_migration_version() -> None:
    """build_run_row stamps the given schema/migration version and timestamps."""
    from tests.storage.conftest import make_result

    now = datetime.now(UTC)
    row = build_run_row(make_result("run-1"), schema_version=7, migration_version=3, now=now)
    assert row.schema_version == 7
    assert row.migration_version == 3
    assert row.created_at == now
    assert row.updated_at == now
    assert row.task is not None
    assert len(row.predictions) == 2


def test_regression_result_round_trips_through_row() -> None:
    """regression_result_to_row / comparison_row_to_result round-trip a RegressionResult."""
    result = make_regression_result(
        baseline_run_id="run-a", candidate_run_id="run-b", overall_severity="CRITICAL"
    )
    row = regression_result_to_row(result, "cmp-1")

    reconstructed = comparison_row_to_result(row)
    assert reconstructed.summary.overall_severity == "CRITICAL"
    assert reconstructed.comparison.new_failures == ["rec-3"]
    assert reconstructed.rule_results[0].rule_name == "accuracy_drop"

    manifest = comparison_row_to_manifest(row)
    assert manifest.comparison_id == "cmp-1"
    assert manifest.baseline_run_id == "run-a"
