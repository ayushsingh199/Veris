"""Tests for `ReportingStep`."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.pipeline.conftest import make_context
from veris.evaluation.filesystem_artifacts import FileSystemArtifactRepository
from veris.evaluation.runner import EvaluationRunner
from veris.pipeline.exceptions import MissingStepOutputError
from veris.pipeline.steps.evaluation import EvaluationStep
from veris.pipeline.steps.reporting import ReportingStep


def test_defaults_are_optional_and_named() -> None:
    """ReportingStep is optional (Part B: partial failure recovery) and named 'reporting'."""
    step = ReportingStep()
    assert step.name == "reporting"
    assert step.required is False


async def test_raises_missing_step_output_without_prior_evaluation() -> None:
    """Running ReportingStep before EvaluationStep raises a clear, typed error."""
    step = ReportingStep()
    with pytest.raises(MissingStepOutputError):
        await step.run(make_context())


async def test_writes_html_report_to_disk(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    tmp_path: Path,
) -> None:
    """A successful run writes an HTML file and sets report_html/report_manifest/report_url."""
    output_dir = tmp_path / "reports"
    step = ReportingStep(output_dir=output_dir)
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())

    result = await step.run(context)

    assert result.report_html is not None and "<html" in result.report_html.lower()
    assert result.report_manifest is not None
    assert result.report_url == str(output_dir / f"{context.evaluation_result.run_id}.html")  # type: ignore[union-attr]
    assert (output_dir / f"{context.evaluation_result.run_id}.html").is_file()  # type: ignore[union-attr]


async def test_public_url_prefix_overrides_local_path(
    evaluation_runner: EvaluationRunner,
    artifact_repository: FileSystemArtifactRepository,
    tmp_path: Path,
) -> None:
    """When public_url_prefix is set, report_url is a hosted URL instead of a local path."""
    step = ReportingStep(
        output_dir=tmp_path / "reports", public_url_prefix="https://reports.example.com"
    )
    context = await EvaluationStep(
        runner=evaluation_runner, artifact_repository=artifact_repository
    ).run(make_context())

    result = await step.run(context)

    run_id = context.evaluation_result.run_id  # type: ignore[union-attr]
    assert result.report_url == f"https://reports.example.com/{run_id}.html"
