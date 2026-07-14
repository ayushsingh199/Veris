"""`GitHubProvider`: the first `SCMProvider` implementation, backed by the GitHub REST API.

Every operation except `set_workflow_summary` is a plain authenticated
HTTP call — no GitHub SDK, matching the rest of Veris's dependency-light
approach to third-party integrations (`SlackChannel`/`WebhookChannel` use
raw `httpx` too). `set_workflow_summary` is the one exception: GitHub
Actions exposes job summaries via a runner-local file
(`$GITHUB_STEP_SUMMARY`), not a REST endpoint.
"""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from veris.pipeline.scm._http import request_json
from veris.pipeline.scm.models import CheckConclusion, CommitState, SCMOperationResult
from veris.pipeline.scm.provider import SCMProvider

_LOGGER = logging.getLogger(__name__)
_API_VERSION = "2022-11-28"


class GitHubProvider(SCMProvider):
    """Reports evaluation results to GitHub via PR comments, statuses, checks, and summaries."""

    name = "github"

    def __init__(
        self,
        *,
        token: str,
        repo: str,
        api_base_url: str = "https://api.github.com",
        timeout: float = 10.0,
        client: httpx.AsyncClient | None = None,
        step_summary_path: str | Path | None = None,
    ) -> None:
        """Initialize the provider.

        Args:
            token: A GitHub token (PAT or Actions `GITHUB_TOKEN`) with
                `repo`/`pull-requests`/`statuses`/`checks` write access.
            repo: The target repository in `'owner/name'` format.
            api_base_url: The GitHub REST API base URL.
            timeout: Request timeout, in seconds.
            client: An injected `httpx.AsyncClient` (for tests); a
                short-lived client is created and closed per call otherwise.
            step_summary_path: Overrides the `$GITHUB_STEP_SUMMARY` file
                path used by `set_workflow_summary` (for tests).

        Raises:
            ValueError: If `token` is blank or `repo` is not `'owner/name'`.
        """
        if not token or not token.strip():
            raise ValueError("token must not be blank")
        if not repo or repo.count("/") != 1 or not all(part for part in repo.split("/")):
            raise ValueError(f"repo must be in 'owner/name' format, got {repo!r}")
        self._token = token
        self._repo = repo
        self._api_base_url = api_base_url.rstrip("/")
        self._timeout = timeout
        self._client = client
        self._step_summary_path = Path(step_summary_path) if step_summary_path else None

    async def post_pr_comment(self, *, pr_number: int, body: str) -> SCMOperationResult:
        """See `SCMProvider.post_pr_comment`. Uses the Issues API (PRs are issues in GitHub)."""
        url = f"{self._api_base_url}/repos/{self._repo}/issues/{pr_number}/comments"
        return await self._request("post_pr_comment", "POST", url, {"body": body})

    async def set_commit_status(
        self, *, commit_sha: str, state: CommitState, description: str, context: str
    ) -> SCMOperationResult:
        """See `SCMProvider.set_commit_status`."""
        url = f"{self._api_base_url}/repos/{self._repo}/statuses/{commit_sha}"
        payload = {"state": state.value, "description": description, "context": context}
        return await self._request("set_commit_status", "POST", url, payload)

    async def create_check_run(
        self,
        *,
        commit_sha: str,
        name: str,
        conclusion: CheckConclusion,
        title: str,
        summary: str,
    ) -> SCMOperationResult:
        """See `SCMProvider.create_check_run`. Always created as an already-completed run."""
        url = f"{self._api_base_url}/repos/{self._repo}/check-runs"
        payload = {
            "name": name,
            "head_sha": commit_sha,
            "status": "completed",
            "conclusion": conclusion.value,
            "output": {"title": title, "summary": summary},
        }
        return await self._request("create_check_run", "POST", url, payload)

    async def set_workflow_summary(self, *, summary: str) -> SCMOperationResult:
        """See `SCMProvider.set_workflow_summary`. Appends to `$GITHUB_STEP_SUMMARY`."""
        path = self._step_summary_path or _env_step_summary_path()
        if path is None:
            _LOGGER.info("GITHUB_STEP_SUMMARY is not set; skipping workflow summary")
            return SCMOperationResult(
                operation="set_workflow_summary",
                success=False,
                error="GITHUB_STEP_SUMMARY is not set",
                performed_at=datetime.now(UTC),
            )
        try:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(summary + "\n")
        except OSError as exc:
            _LOGGER.warning("Failed to write workflow summary: %s", exc)
            return SCMOperationResult(
                operation="set_workflow_summary",
                success=False,
                error=str(exc),
                performed_at=datetime.now(UTC),
            )
        return SCMOperationResult(
            operation="set_workflow_summary", success=True, performed_at=datetime.now(UTC)
        )

    def _headers(self) -> dict[str, str]:
        """Build the standard authenticated GitHub REST API headers.

        Returns:
            Headers including the bearer token and API version pin.
        """
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": _API_VERSION,
        }

    async def _request(
        self, operation: str, method: str, url: str, payload: dict[str, Any]
    ) -> SCMOperationResult:
        """Send one authenticated request and wrap the outcome as an `SCMOperationResult`.

        Args:
            operation: The logical operation name, e.g. `'post_pr_comment'`.
            method: The HTTP method.
            url: The full request URL.
            payload: The JSON request body.

        Returns:
            The `SCMOperationResult`; failures are reported, never raised.
        """
        success, error, response_metadata = await request_json(
            client=self._client,
            method=method,
            url=url,
            json_body=payload,
            headers=self._headers(),
            timeout=self._timeout,
        )
        if not success:
            _LOGGER.warning("GitHub operation failed: operation=%s error=%s", operation, error)
        return SCMOperationResult(
            operation=operation,
            success=success,
            error=error,
            response_metadata=response_metadata,
            performed_at=datetime.now(UTC),
        )


def _env_step_summary_path() -> Path | None:
    """Read the `$GITHUB_STEP_SUMMARY` path from the environment.

    Returns:
        The path GitHub Actions provides for job summaries, or None
        outside an Actions runner.
    """
    raw = os.environ.get("GITHUB_STEP_SUMMARY")
    return Path(raw) if raw else None
