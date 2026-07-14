"""`MockSCMProvider`: an in-memory `SCMProvider` test double."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.pipeline.scm.models import CheckConclusion, CommitState, SCMOperationResult
from veris.pipeline.scm.provider import SCMProvider

_LOGGER = logging.getLogger(__name__)


class MockSCMProvider(SCMProvider):
    """Records every call in memory. Never touches the network.

    Used throughout `tests/pipeline/` in place of `GitHubProvider` — no
    test in this repository ever calls a real SCM API.
    """

    name = "mock"

    def __init__(self, *, should_fail: bool = False) -> None:
        """Initialize the provider.

        Args:
            should_fail: If True, every operation returns a failed result
                (and does not append to its recording list) — for testing
                pipeline behavior when the SCM platform is unreachable.
        """
        self._should_fail = should_fail
        self.posted_comments: list[tuple[int, str]] = []
        self.commit_statuses: list[tuple[str, CommitState, str, str]] = []
        self.check_runs: list[tuple[str, str, CheckConclusion, str, str]] = []
        self.workflow_summaries: list[str] = []

    async def post_pr_comment(self, *, pr_number: int, body: str) -> SCMOperationResult:
        """Record the comment (unless configured to fail) and return immediately."""
        if self._should_fail:
            return self._failure("post_pr_comment")
        self.posted_comments.append((pr_number, body))
        _LOGGER.debug("Mock SCM provider recorded PR comment: pr_number=%d", pr_number)
        return self._success("post_pr_comment")

    async def set_commit_status(
        self, *, commit_sha: str, state: CommitState, description: str, context: str
    ) -> SCMOperationResult:
        """Record the commit status (unless configured to fail) and return immediately."""
        if self._should_fail:
            return self._failure("set_commit_status")
        self.commit_statuses.append((commit_sha, state, description, context))
        _LOGGER.debug("Mock SCM provider recorded commit status: state=%s", state.value)
        return self._success("set_commit_status")

    async def create_check_run(
        self,
        *,
        commit_sha: str,
        name: str,
        conclusion: CheckConclusion,
        title: str,
        summary: str,
    ) -> SCMOperationResult:
        """Record the check run (unless configured to fail) and return immediately."""
        if self._should_fail:
            return self._failure("create_check_run")
        self.check_runs.append((commit_sha, name, conclusion, title, summary))
        _LOGGER.debug("Mock SCM provider recorded check run: conclusion=%s", conclusion.value)
        return self._success("create_check_run")

    async def set_workflow_summary(self, *, summary: str) -> SCMOperationResult:
        """Record the workflow summary (unless configured to fail) and return immediately."""
        if self._should_fail:
            return self._failure("set_workflow_summary")
        self.workflow_summaries.append(summary)
        _LOGGER.debug("Mock SCM provider recorded workflow summary")
        return self._success("set_workflow_summary")

    def _success(self, operation: str) -> SCMOperationResult:
        """Build a successful result for the given operation."""
        return SCMOperationResult(operation=operation, success=True, performed_at=datetime.now(UTC))

    def _failure(self, operation: str) -> SCMOperationResult:
        """Build a simulated-failure result for the given operation."""
        _LOGGER.info("Mock SCM provider simulating failure: operation=%s", operation)
        return SCMOperationResult(
            operation=operation,
            success=False,
            error="simulated failure",
            performed_at=datetime.now(UTC),
        )
