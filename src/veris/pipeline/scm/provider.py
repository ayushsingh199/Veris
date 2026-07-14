"""`SCMProvider`: the interface every source-control platform implements.

GitHub is the first implementation, not a special case baked into the
port. A future `GitLabProvider` or `AzureDevOpsProvider` implements exactly
these four operations — PR comments, commit status, check runs, and
workflow summaries — with no change to `EvaluationPipeline`, any
`PipelineStep`, or the Markdown renderer.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.pipeline.scm.models import CheckConclusion, CommitState, SCMOperationResult


class SCMProvider(ABC):
    """Storage-agnostic interface for reporting evaluation results back to an SCM platform."""

    name: str

    @abstractmethod
    async def post_pr_comment(self, *, pr_number: int, body: str) -> SCMOperationResult:
        """Post (or update) a comment on a pull request.

        Args:
            pr_number: The pull request number to comment on.
            body: The comment body, e.g. Markdown from `render_pr_comment()`.

        Returns:
            An `SCMOperationResult`; implementations must never raise for
            delivery failures — those are reported via `success=False`.
        """

    @abstractmethod
    async def set_commit_status(
        self, *, commit_sha: str, state: CommitState, description: str, context: str
    ) -> SCMOperationResult:
        """Set a commit status check.

        Args:
            commit_sha: The commit to set a status on.
            state: The status state. `FAILURE`/`ERROR` is what a branch
                protection rule keyed on this `context` treats as merge-blocking.
            description: A short human-readable description.
            context: The status check's identifying name, e.g. `'veris/evaluate'`.

        Returns:
            An `SCMOperationResult`.
        """

    @abstractmethod
    async def create_check_run(
        self,
        *,
        commit_sha: str,
        name: str,
        conclusion: CheckConclusion,
        title: str,
        summary: str,
    ) -> SCMOperationResult:
        """Create a completed check run.

        Args:
            commit_sha: The commit the check run reports on.
            name: The check run's name, e.g. `'veris/regression'`.
            conclusion: The check's conclusion. `FAILURE` is what a branch
                protection rule required on this `name` treats as merge-blocking.
            title: A short title shown in the check's summary.
            summary: The full Markdown summary body.

        Returns:
            An `SCMOperationResult`.
        """

    @abstractmethod
    async def set_workflow_summary(self, *, summary: str) -> SCMOperationResult:
        """Append to the current workflow run's job summary, if the platform supports one.

        Args:
            summary: The Markdown content to append.

        Returns:
            An `SCMOperationResult`.
        """
