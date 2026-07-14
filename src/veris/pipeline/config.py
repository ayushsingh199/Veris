"""Workflow configuration models (Part G): triggers, thresholds, branch rules,
artifact retention, notification behavior, and caching.

These are the typed, testable backing models for the declarative choices
made in `.github/workflows/*.yml` — the YAML files themselves stay plain
GitHub Actions configuration (validated by `yaml.safe_load()` in tests),
but every *decision* a workflow author has to make (which branches trigger
a run, what severity blocks a merge, how long artifacts are retained) has
a corresponding, validated model here.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.pipeline.merge_policy import MergePolicy
from veris.regression.severity import list_severities


class TriggerConfig(BaseModel):
    """When a workflow should run."""

    model_config = ConfigDict(frozen=True)

    push_branches: list[str] = Field(
        default_factory=lambda: ["main"], description="Branches that trigger a run on push."
    )
    on_pull_request: bool = Field(
        default=True, description="Whether PRs against push_branches trigger a run."
    )
    path_filters: list[str] = Field(
        default_factory=lambda: ["prompts/**", "golden_dataset/**"],
        description="Only changes under these paths trigger a run.",
    )
    schedule_cron: str | None = Field(
        default=None, description="A cron expression for scheduled runs (nightly/drift), if any."
    )
    allow_manual_dispatch: bool = Field(
        default=True, description="Whether the workflow can be triggered manually."
    )


class ThresholdConfig(BaseModel):
    """Severity thresholds that drive merge blocking and notification behavior."""

    model_config = ConfigDict(frozen=True)

    block_severity: str = Field(
        default="CRITICAL", description="The minimum severity that blocks a merge."
    )
    warning_severity: str = Field(
        default="WARNING", description="The minimum severity considered alert-worthy."
    )

    @field_validator("block_severity", "warning_severity")
    @classmethod
    def _validate_severity(cls, value: str) -> str:
        """Ensure the value is a registered severity name.

        Args:
            value: The raw severity field value.

        Returns:
            The validated severity name.

        Raises:
            ValueError: If the value is not a registered severity.
        """
        known = list_severities()
        if value not in known:
            raise ValueError(f"severity must be one of {known}, got {value!r}")
        return value


class BranchRuleConfig(BaseModel):
    """Which branches are protected, and which are exempt from merge blocking."""

    model_config = ConfigDict(frozen=True)

    protected_branches: list[str] = Field(
        default_factory=lambda: ["main"], description="Branches merge blocking applies to."
    )
    exempt_branches: list[str] = Field(
        default_factory=list,
        description="Branches (e.g. experimental/draft) exempt from merge blocking.",
    )


class ArtifactRetentionConfig(BaseModel):
    """How long generated artifacts (reports, predictions) are kept."""

    model_config = ConfigDict(frozen=True)

    retention_days: int = Field(
        default=30, description="Days GitHub Actions retains uploaded artifacts."
    )
    upload_reports: bool = Field(default=True, description="Whether to upload the HTML report.")
    upload_raw_predictions: bool = Field(
        default=False, description="Whether to upload raw prediction JSON artifacts."
    )

    @field_validator("retention_days")
    @classmethod
    def _reject_non_positive(cls, value: int) -> int:
        """Reject a non-positive retention period.

        Args:
            value: The raw `retention_days` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is not positive.
        """
        if value < 1:
            raise ValueError("retention_days must be at least 1")
        return value


class NotificationBehaviorConfig(BaseModel):
    """When the pipeline should notify engineers and/or comment on a PR."""

    model_config = ConfigDict(frozen=True)

    notify_on_pass: bool = Field(
        default=False, description="Notify even when there's no regression."
    )
    notify_on_warning: bool = Field(
        default=True, description="Notify on WARNING-severity comparisons."
    )
    notify_on_critical: bool = Field(
        default=True, description="Notify on CRITICAL-severity comparisons."
    )
    comment_on_pr: bool = Field(default=True, description="Post a PR comment via the SCM provider.")


class CachingConfig(BaseModel):
    """Dependency caching behavior for CI runs."""

    model_config = ConfigDict(frozen=True)

    cache_dependencies: bool = Field(
        default=True, description="Whether to cache installed dependencies."
    )
    cache_key_prefix: str = Field(default="veris-deps", description="Prefix for the cache key.")

    @field_validator("cache_key_prefix")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank cache_key_prefix.

        Args:
            value: The raw `cache_key_prefix` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("cache_key_prefix must not be blank")
        return value


class PipelineConfig(BaseModel):
    """The complete, typed configuration a `.github/workflows/*.yml` file declaratively encodes."""

    model_config = ConfigDict(frozen=True)

    trigger: TriggerConfig = Field(default_factory=TriggerConfig)
    threshold: ThresholdConfig = Field(default_factory=ThresholdConfig)
    branch_rule: BranchRuleConfig = Field(default_factory=BranchRuleConfig)
    artifact_retention: ArtifactRetentionConfig = Field(default_factory=ArtifactRetentionConfig)
    notification_behavior: NotificationBehaviorConfig = Field(
        default_factory=NotificationBehaviorConfig
    )
    caching: CachingConfig = Field(default_factory=CachingConfig)

    def to_merge_policy(self) -> MergePolicy:
        """Build the `MergePolicy` this configuration describes.

        Returns:
            A `MergePolicy` using `threshold.block_severity` and
            `branch_rule.exempt_branches` — the single point where this
            declarative configuration becomes an executable decision.
        """
        return MergePolicy(
            block_severity=self.threshold.block_severity,
            exempt_branches=self.branch_rule.exempt_branches,
        )
