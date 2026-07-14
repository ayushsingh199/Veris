"""Tests for `MergePolicy` and `MergeDecision`."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.pipeline.merge_policy import MergeDecision, MergePolicy
from veris.regression.exceptions import UnknownSeverityError


def test_rejects_unregistered_block_severity() -> None:
    """block_severity must be a registered severity name."""
    with pytest.raises(ValueError, match="must be one of"):
        MergePolicy(block_severity="NOT_A_SEVERITY")


def test_merge_decision_rejects_blank_reason() -> None:
    """MergeDecision.reason must not be blank."""
    with pytest.raises(ValidationError):
        MergeDecision(should_block=False, reason=" ")


def test_default_policy_blocks_only_critical() -> None:
    """The default policy (block_severity=CRITICAL) allows WARNING through."""
    policy = MergePolicy()
    assert policy.evaluate(branch="feature/x", overall_severity="WARNING").should_block is False
    assert policy.evaluate(branch="feature/x", overall_severity="CRITICAL").should_block is True
    assert policy.evaluate(branch="feature/x", overall_severity="PASS").should_block is False


def test_custom_threshold_blocks_on_warning_too() -> None:
    """A stricter block_severity blocks WARNING as well as CRITICAL (Part F: custom thresholds)."""
    policy = MergePolicy(block_severity="WARNING")
    assert policy.evaluate(branch="main", overall_severity="WARNING").should_block is True
    assert policy.evaluate(branch="main", overall_severity="PASS").should_block is False


def test_exempt_branch_is_never_blocked() -> None:
    """A branch in exempt_branches is never blocked, regardless of severity."""
    policy = MergePolicy(block_severity="WARNING", exempt_branches=["experimental/x"])
    decision = policy.evaluate(branch="experimental/x", overall_severity="CRITICAL")
    assert decision.should_block is False
    assert "exempt" in decision.reason


def test_non_exempt_branch_still_blocked() -> None:
    """A branch not listed in exempt_branches is still subject to the threshold."""
    policy = MergePolicy(exempt_branches=["experimental/x"])
    decision = policy.evaluate(branch="main", overall_severity="CRITICAL")
    assert decision.should_block is True


def test_evaluate_raises_for_unknown_overall_severity() -> None:
    """An unregistered overall_severity raises rather than silently passing."""
    policy = MergePolicy()
    with pytest.raises(UnknownSeverityError):
        policy.evaluate(branch="main", overall_severity="NOT_A_SEVERITY")
