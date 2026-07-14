"""Tests for `SCMOperationResult` and its enums."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from veris.pipeline.scm.models import CheckConclusion, CommitState, SCMOperationResult


def test_operation_must_not_be_blank() -> None:
    """operation must not be blank."""
    with pytest.raises(ValidationError):
        SCMOperationResult(operation=" ", success=True, performed_at=datetime.now(UTC))


def test_performed_at_must_be_timezone_aware() -> None:
    """performed_at must carry a UTC offset."""
    with pytest.raises(ValidationError):
        SCMOperationResult(
            operation="post_pr_comment", success=True, performed_at=datetime(2026, 1, 1)
        )


def test_commit_state_and_check_conclusion_values() -> None:
    """Enum members expose the exact GitHub API string values."""
    assert CommitState.FAILURE.value == "failure"
    assert CheckConclusion.SUCCESS.value == "success"
