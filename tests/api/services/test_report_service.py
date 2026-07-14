"""Tests for `ReportService`, against a real store/runner/builder stack."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.pipeline.conftest import make_task
from tests.storage.conftest import make_regression_result
from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.services.report_service import ReportService
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.reporting.builder import ReportBuilder
from veris.storage.sqlite import SQLiteRunStore


async def _persist_one_run(evaluation_runner: EvaluationRunner, store: SQLiteRunStore) -> str:
    result = await evaluation_runner.run(make_task())
    store.save_run(result)
    return result.run_id


def test_build_report_raises_without_a_store(tmp_path: Path) -> None:
    """build_report raises ServiceUnavailableAPIError when no RunStore is configured."""
    service = ReportService(
        run_store=None,
        comparison_repository=None,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )
    with pytest.raises(ServiceUnavailableAPIError):
        service.build_report("run-1")


async def test_build_report_produces_html_and_manifest(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
    tmp_path: Path,
) -> None:
    """build_report assembles a view model, manifest, and HTML for a persisted run."""
    run_id = await _persist_one_run(evaluation_runner, store)
    service = ReportService(
        run_store=store,
        comparison_repository=store,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )

    _view_model, manifest, html = service.build_report(run_id)

    assert manifest.run_id == run_id
    assert "<html" in html.lower()


async def test_build_report_omits_regression_without_a_comparison_repository(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
    tmp_path: Path,
) -> None:
    """build_report succeeds with no regression section when no ComparisonRepository is configured."""
    run_id = await _persist_one_run(evaluation_runner, store)
    service = ReportService(
        run_store=store,
        comparison_repository=None,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )

    view_model, _manifest, _html = service.build_report(run_id)

    assert view_model.regression is None


async def test_build_report_includes_a_matching_regression(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
    tmp_path: Path,
) -> None:
    """build_report finds and includes the comparison whose candidate run matches."""
    run_id = await _persist_one_run(evaluation_runner, store)
    store.save_comparison(
        make_regression_result(
            baseline_run_id="some-other-run",
            candidate_run_id=run_id,
            task_name="pipeline_fake_task",
            overall_severity="WARNING",
        )
    )
    service = ReportService(
        run_store=store,
        comparison_repository=store,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )

    view_model, _manifest, _html = service.build_report(run_id)

    assert view_model.regression is not None
    assert view_model.regression.candidate_run_id == run_id


async def test_get_cached_html_returns_none_before_generation(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
    tmp_path: Path,
) -> None:
    """get_cached_html returns None until generate_and_cache has run."""
    run_id = await _persist_one_run(evaluation_runner, store)
    service = ReportService(
        run_store=store,
        comparison_repository=store,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )
    assert service.get_cached_html(run_id) is None


async def test_generate_and_cache_writes_html_to_disk(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    store: SQLiteRunStore,
    tmp_path: Path,
) -> None:
    """generate_and_cache writes the report so get_cached_html finds it afterward."""
    run_id = await _persist_one_run(evaluation_runner, store)
    service = ReportService(
        run_store=store,
        comparison_repository=store,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )

    service.generate_and_cache(run_id)

    cached = service.get_cached_html(run_id)
    assert cached is not None
    assert "<html" in cached.lower()
    assert (tmp_path / f"{run_id}.html").is_file()


def test_generate_and_cache_swallows_failures(tmp_path: Path) -> None:
    """generate_and_cache never raises, even if build_report fails (it's a background task)."""
    service = ReportService(
        run_store=None,
        comparison_repository=None,
        report_builder=ReportBuilder(),
        output_dir=tmp_path,
    )
    service.generate_and_cache("run-1")  # must not raise
    assert service.get_cached_html("run-1") is None
