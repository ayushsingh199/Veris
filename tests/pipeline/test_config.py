"""Tests for the Part G workflow configuration models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from veris.pipeline.config import (
    ArtifactRetentionConfig,
    BranchRuleConfig,
    CachingConfig,
    NotificationBehaviorConfig,
    PipelineConfig,
    ThresholdConfig,
    TriggerConfig,
)
from veris.pipeline.merge_policy import MergePolicy


def test_trigger_config_defaults() -> None:
    """TriggerConfig has sensible zero-config defaults."""
    trigger = TriggerConfig()
    assert trigger.push_branches == ["main"]
    assert trigger.on_pull_request is True
    assert trigger.schedule_cron is None
    assert trigger.allow_manual_dispatch is True


def test_threshold_config_rejects_unregistered_severity() -> None:
    """block_severity and warning_severity must be registered severities."""
    with pytest.raises(ValidationError):
        ThresholdConfig(block_severity="NOT_A_SEVERITY")
    with pytest.raises(ValidationError):
        ThresholdConfig(warning_severity="NOT_A_SEVERITY")


def test_branch_rule_config_defaults() -> None:
    """BranchRuleConfig protects main and exempts nothing by default."""
    branch_rule = BranchRuleConfig()
    assert branch_rule.protected_branches == ["main"]
    assert branch_rule.exempt_branches == []


def test_artifact_retention_config_rejects_non_positive_days() -> None:
    """retention_days must be at least 1."""
    with pytest.raises(ValidationError):
        ArtifactRetentionConfig(retention_days=0)


def test_artifact_retention_config_accepts_positive_days() -> None:
    """A positive retention_days value is accepted unchanged."""
    assert ArtifactRetentionConfig(retention_days=14).retention_days == 14


def test_notification_behavior_config_defaults() -> None:
    """Notifications are opt-out for warning/critical, opt-in for pass."""
    behavior = NotificationBehaviorConfig()
    assert behavior.notify_on_pass is False
    assert behavior.notify_on_warning is True
    assert behavior.notify_on_critical is True
    assert behavior.comment_on_pr is True


def test_caching_config_rejects_blank_prefix() -> None:
    """cache_key_prefix must not be blank."""
    with pytest.raises(ValidationError):
        CachingConfig(cache_key_prefix=" ")


def test_caching_config_accepts_custom_prefix() -> None:
    """A non-blank cache_key_prefix is accepted unchanged."""
    assert CachingConfig(cache_key_prefix="custom-prefix").cache_key_prefix == "custom-prefix"


def test_pipeline_config_composes_all_subconfigs_with_defaults() -> None:
    """A zero-arg PipelineConfig has every subconfig populated with its own defaults."""
    config = PipelineConfig()
    assert isinstance(config.trigger, TriggerConfig)
    assert isinstance(config.threshold, ThresholdConfig)
    assert isinstance(config.branch_rule, BranchRuleConfig)
    assert isinstance(config.artifact_retention, ArtifactRetentionConfig)
    assert isinstance(config.notification_behavior, NotificationBehaviorConfig)
    assert isinstance(config.caching, CachingConfig)


def test_to_merge_policy_uses_threshold_and_branch_rule() -> None:
    """to_merge_policy() builds a MergePolicy from threshold.block_severity and exempt_branches."""
    config = PipelineConfig(
        threshold=ThresholdConfig(block_severity="WARNING"),
        branch_rule=BranchRuleConfig(exempt_branches=["experimental/x"]),
    )
    policy = config.to_merge_policy()
    assert isinstance(policy, MergePolicy)
    assert policy.evaluate(branch="main", overall_severity="WARNING").should_block is True
    assert (
        policy.evaluate(branch="experimental/x", overall_severity="CRITICAL").should_block is False
    )
