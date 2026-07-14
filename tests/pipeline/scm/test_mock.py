"""Tests for `MockSCMProvider`."""

from __future__ import annotations

from veris.pipeline.scm.mock import MockSCMProvider
from veris.pipeline.scm.models import CheckConclusion, CommitState


async def test_records_pr_comment() -> None:
    """post_pr_comment succeeds and is recorded in memory."""
    provider = MockSCMProvider()
    result = await provider.post_pr_comment(pr_number=7, body="hello")
    assert result.success is True
    assert provider.posted_comments == [(7, "hello")]


async def test_records_commit_status() -> None:
    """set_commit_status succeeds and is recorded in memory."""
    provider = MockSCMProvider()
    result = await provider.set_commit_status(
        commit_sha="abc", state=CommitState.SUCCESS, description="ok", context="veris/evaluate"
    )
    assert result.success is True
    assert provider.commit_statuses == [("abc", CommitState.SUCCESS, "ok", "veris/evaluate")]


async def test_records_check_run() -> None:
    """create_check_run succeeds and is recorded in memory."""
    provider = MockSCMProvider()
    result = await provider.create_check_run(
        commit_sha="abc",
        name="veris/evaluate",
        conclusion=CheckConclusion.FAILURE,
        title="Failed",
        summary="details",
    )
    assert result.success is True
    assert provider.check_runs == [
        ("abc", "veris/evaluate", CheckConclusion.FAILURE, "Failed", "details")
    ]


async def test_records_workflow_summary() -> None:
    """set_workflow_summary succeeds and is recorded in memory."""
    provider = MockSCMProvider()
    result = await provider.set_workflow_summary(summary="all good")
    assert result.success is True
    assert provider.workflow_summaries == ["all good"]


async def test_should_fail_returns_failures_without_recording() -> None:
    """A provider configured to fail returns failed results and records nothing."""
    provider = MockSCMProvider(should_fail=True)
    comment_result = await provider.post_pr_comment(pr_number=1, body="x")
    status_result = await provider.set_commit_status(
        commit_sha="x", state=CommitState.SUCCESS, description="x", context="x"
    )
    check_result = await provider.create_check_run(
        commit_sha="x", name="x", conclusion=CheckConclusion.SUCCESS, title="x", summary="x"
    )
    summary_result = await provider.set_workflow_summary(summary="x")

    assert not comment_result.success
    assert not status_result.success
    assert not check_result.success
    assert not summary_result.success
    assert provider.posted_comments == []
    assert provider.commit_statuses == []
    assert provider.check_runs == []
    assert provider.workflow_summaries == []
