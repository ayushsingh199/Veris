"""SCM (source control management) abstraction: GitHub today, any provider tomorrow.

`SCMProvider` is the port; `GitHubProvider` is the only production
implementation and `MockSCMProvider` is the test double. Nothing outside
this package (the pipeline steps, the Markdown renderer, the CLI) ever
imports `GitHubProvider` directly except at composition time.
"""

from __future__ import annotations

from veris.pipeline.scm.github import GitHubProvider
from veris.pipeline.scm.mock import MockSCMProvider
from veris.pipeline.scm.models import CheckConclusion, CommitState, SCMOperationResult
from veris.pipeline.scm.provider import SCMProvider

__all__ = [
    "CheckConclusion",
    "CommitState",
    "GitHubProvider",
    "MockSCMProvider",
    "SCMOperationResult",
    "SCMProvider",
]
