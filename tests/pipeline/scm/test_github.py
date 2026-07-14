"""Tests for `GitHubProvider`. Never sends a real HTTP request — always a `MockTransport`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from veris.pipeline.scm.github import GitHubProvider
from veris.pipeline.scm.models import CheckConclusion, CommitState


def test_rejects_blank_token() -> None:
    """A blank token is rejected at construction time."""
    with pytest.raises(ValueError, match="token"):
        GitHubProvider(token="  ", repo="acme/widgets")


@pytest.mark.parametrize("repo", ["", "no-slash", "too/many/slashes", "acme/", "/widgets"])
def test_rejects_malformed_repo(repo: str) -> None:
    """repo must be exactly 'owner/name'."""
    with pytest.raises(ValueError, match="repo"):
        GitHubProvider(token="tok", repo=repo)


def _make_provider(handler: Any, **kwargs: Any) -> GitHubProvider:
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return GitHubProvider(token="tok", repo="acme/widgets", client=client, **kwargs)


async def test_post_pr_comment_sends_expected_request() -> None:
    """post_pr_comment POSTs to the issues comments endpoint with the body as JSON."""
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["payload"] = json.loads(request.content)
        captured["auth"] = request.headers["Authorization"]
        return httpx.Response(201, json={"id": 1})

    provider = _make_provider(handler)
    result = await provider.post_pr_comment(pr_number=42, body="hello world")

    assert result.success is True
    assert result.operation == "post_pr_comment"
    assert captured["method"] == "POST"
    assert captured["url"] == "https://api.github.com/repos/acme/widgets/issues/42/comments"
    assert captured["payload"] == {"body": "hello world"}
    assert captured["auth"] == "Bearer tok"


async def test_set_commit_status_sends_expected_request() -> None:
    """set_commit_status POSTs to the statuses endpoint with state/description/context."""
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["payload"] = json.loads(request.content)
        return httpx.Response(201, json={})

    provider = _make_provider(handler)
    result = await provider.set_commit_status(
        commit_sha="abc123",
        state=CommitState.FAILURE,
        description="Evaluation failed",
        context="veris/evaluate",
    )

    assert result.success is True
    assert captured["url"] == "https://api.github.com/repos/acme/widgets/statuses/abc123"
    assert captured["payload"] == {
        "state": "failure",
        "description": "Evaluation failed",
        "context": "veris/evaluate",
    }


async def test_create_check_run_sends_expected_request() -> None:
    """create_check_run POSTs a completed check run with the given conclusion."""
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["payload"] = json.loads(request.content)
        return httpx.Response(201, json={})

    provider = _make_provider(handler)
    result = await provider.create_check_run(
        commit_sha="abc123",
        name="veris/regression",
        conclusion=CheckConclusion.SUCCESS,
        title="All good",
        summary="Nothing regressed.",
    )

    assert result.success is True
    assert captured["url"] == "https://api.github.com/repos/acme/widgets/check-runs"
    assert captured["payload"] == {
        "name": "veris/regression",
        "head_sha": "abc123",
        "status": "completed",
        "conclusion": "success",
        "output": {"title": "All good", "summary": "Nothing regressed."},
    }


async def test_operation_reports_failure_on_error_status() -> None:
    """A non-2xx response is reported as a failed SCMOperationResult, never raised."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"message": "Not Found"})

    provider = _make_provider(handler)
    result = await provider.post_pr_comment(pr_number=1, body="x")

    assert result.success is False
    assert result.error is not None
    assert result.response_metadata["status_code"] == 404


async def test_operation_reports_failure_on_connection_error() -> None:
    """A transport-level failure (no response at all) is also reported, never raised."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    provider = _make_provider(handler)
    result = await provider.post_pr_comment(pr_number=1, body="x")

    assert result.success is False
    assert result.error is not None
    assert result.response_metadata == {}


async def test_set_workflow_summary_appends_to_configured_path(tmp_path: Path) -> None:
    """set_workflow_summary appends the summary text to the step_summary_path file."""
    summary_path = tmp_path / "summary.md"
    summary_path.write_text("existing\n", encoding="utf-8")
    provider = GitHubProvider(token="tok", repo="acme/widgets", step_summary_path=summary_path)

    result = await provider.set_workflow_summary(summary="new content")

    assert result.success is True
    assert summary_path.read_text(encoding="utf-8") == "existing\nnew content\n"


async def test_set_workflow_summary_reports_os_error(tmp_path: Path) -> None:
    """A path that can't be opened for writing (e.g. a directory) fails without raising."""
    provider = GitHubProvider(token="tok", repo="acme/widgets", step_summary_path=tmp_path)
    result = await provider.set_workflow_summary(summary="x")
    assert result.success is False
    assert result.error is not None


async def test_set_workflow_summary_fails_gracefully_without_a_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With no GITHUB_STEP_SUMMARY and no override, the operation fails without raising."""
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    provider = GitHubProvider(token="tok", repo="acme/widgets")
    result = await provider.set_workflow_summary(summary="x")
    assert result.success is False
    assert result.error is not None
