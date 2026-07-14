"""Tests for `PipelineContext`, `StepResult`, and `PipelineResult`."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from tests.pipeline.conftest import make_context, make_task
from veris.pipeline.models import ExitCode, PipelineResult, PipelineStatus, StepResult


def test_context_rejects_blank_branch_and_commit_sha() -> None:
    """branch and commit_sha must not be blank."""
    with pytest.raises(ValidationError):
        make_context(branch="  ")
    with pytest.raises(ValidationError):
        make_context(commit_sha="")


def test_context_defaults_every_optional_field() -> None:
    """A freshly built context has every step-populated field unset."""
    context = make_context()
    assert context.pr_number is None
    assert context.resolved_prompt_version is None
    assert context.dataset_record_count is None
    assert context.evaluation_result is None
    assert context.artifact_manifest is None
    assert context.run_metadata is None
    assert context.history == []
    assert context.regression_result is None
    assert context.report_html is None
    assert context.report_manifest is None
    assert context.report_url is None
    assert context.notification_results == []


def test_context_is_mutable_and_validates_on_assignment() -> None:
    """Unlike every other Veris model, PipelineContext can be mutated in place."""
    context = make_context()
    context.resolved_prompt_version = "v2"
    assert context.resolved_prompt_version == "v2"

    with pytest.raises(ValidationError):
        context.branch = ""


def test_context_task_is_reachable_and_typed() -> None:
    """The task field carries through unchanged."""
    task = make_task(model="gpt-4o-mini")
    context = make_context(task=task)
    assert context.task.model == "gpt-4o-mini"


def test_step_result_rejects_blank_step_name() -> None:
    """step_name must not be blank."""
    now = datetime.now(UTC)
    with pytest.raises(ValidationError):
        StepResult(step_name=" ", status=PipelineStatus.SUCCESS, started_at=now, completed_at=now)


def test_step_result_duration_seconds() -> None:
    """duration_seconds is the elapsed time between started_at and completed_at."""
    started = datetime.now(UTC)
    completed = started + timedelta(seconds=2.5)
    result = StepResult(
        step_name="load_prompt",
        status=PipelineStatus.SUCCESS,
        started_at=started,
        completed_at=completed,
    )
    assert result.duration_seconds == pytest.approx(2.5)


def test_pipeline_result_duration_seconds() -> None:
    """PipelineResult.duration_seconds mirrors StepResult's."""
    started = datetime.now(UTC)
    completed = started + timedelta(seconds=1.0)
    result = PipelineResult(
        status=PipelineStatus.SUCCESS,
        exit_code=ExitCode.SUCCESS,
        context=make_context(),
        step_results=[],
        started_at=started,
        completed_at=completed,
    )
    assert result.duration_seconds == pytest.approx(1.0)


def test_exit_code_values_are_strongly_typed_and_distinct() -> None:
    """Every ExitCode value is a distinct int, per Part F."""
    values = {code.value for code in ExitCode}
    assert values == {0, 1, 2, 3}
