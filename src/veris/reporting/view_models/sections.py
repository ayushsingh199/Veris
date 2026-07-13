"""Section view models: the typed, pre-formatted data every template partial renders.

Every field here is already display-ready (formatted strings, `Badge`s) —
section builders (`veris.reporting.sections`) do all the formatting and
domain-model interpretation; templates only substitute values.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from veris.reporting.view_models.badges import Badge


class OverviewSection(BaseModel):
    """Top-of-report summary: what was run, against what, with what outcome."""

    model_config = ConfigDict(frozen=True)

    run_id: str
    task_name: str
    model: str
    provider: str
    prompt_version: str | None
    dataset_version: str | None
    status_badge: Badge
    total_records: int
    successful_predictions: int
    failed_predictions: int
    success_rate_display: str
    duration_display: str
    started_at_display: str


class MetricRowVM(BaseModel):
    """One metric's value, optionally compared against a baseline."""

    model_config = ConfigDict(frozen=True)

    name: str
    display_value: str
    baseline_display_value: str | None = None
    delta_display: str | None = None
    trend: Literal["up", "down", "flat"] | None = None


class MetricSection(BaseModel):
    """Every metric computed for this run."""

    model_config = ConfigDict(frozen=True)

    rows: list[MetricRowVM] = Field(default_factory=list)


class RegressionSection(BaseModel):
    """The rolled-up outcome of a baseline-vs-candidate comparison."""

    model_config = ConfigDict(frozen=True)

    baseline_run_id: str
    candidate_run_id: str
    overall_severity_badge: Badge
    regression_score_display: str
    rules_passed: int
    rules_failed: int
    compared_at_display: str
    new_failures_count: int
    resolved_failures_count: int
    unchanged_failures_count: int


class RuleResultRowVM(BaseModel):
    """One regression rule's verdict."""

    model_config = ConfigDict(frozen=True)

    rule_name: str
    severity_badge: Badge
    pass_fail_badge: Badge
    message: str


class RuleResultsSection(BaseModel):
    """Every regression rule's verdict for this comparison."""

    model_config = ConfigDict(frozen=True)

    rows: list[RuleResultRowVM] = Field(default_factory=list)


class PredictionRowVM(BaseModel):
    """One dataset record's prediction, optionally diffed against a baseline."""

    model_config = ConfigDict(frozen=True)

    record_id: str
    status_badge: Badge
    diff_class: str | None = None
    expected_display: str
    actual_display: str
    error: str | None = None
    latency_display: str | None = None


class PredictionSection(BaseModel):
    """A (possibly capped) table of prediction rows."""

    model_config = ConfigDict(frozen=True)

    rows: list[PredictionRowVM] = Field(default_factory=list)
    total_shown: int
    total_available: int


class ArtifactFileVM(BaseModel):
    """One logical artifact file entry."""

    model_config = ConfigDict(frozen=True)

    logical_name: str
    filename: str


class ArtifactSection(BaseModel):
    """Where a run's artifacts are stored, and what files exist."""

    model_config = ConfigDict(frozen=True)

    run_id: str
    artifact_dir: str
    files: list[ArtifactFileVM] = Field(default_factory=list)
    created_at_display: str


class RunMetadataSection(BaseModel):
    """Identity and provenance details for the run being reported on."""

    model_config = ConfigDict(frozen=True)

    run_id: str
    task_name: str
    model: str
    provider: str
    prompt_version: str | None
    dataset_version: str | None
    tags: list[str] = Field(default_factory=list)
    started_at_display: str
    completed_at_display: str
    duration_display: str


class TimelineEntryVM(BaseModel):
    """One historical run's summary row in the timeline table."""

    model_config = ConfigDict(frozen=True)

    run_id: str
    started_at_display: str
    duration_display: str
    status_badge: Badge


class TimelineSection(BaseModel):
    """A chronological table of prior runs for the same task."""

    model_config = ConfigDict(frozen=True)

    entries: list[TimelineEntryVM] = Field(default_factory=list)


class StorageMetadataSection(BaseModel):
    """Persistence bookkeeping for this run, when it was loaded from a durable store."""

    model_config = ConfigDict(frozen=True)

    backend: str
    schema_version: int
    migration_version: int
    created_at_display: str
    updated_at_display: str
