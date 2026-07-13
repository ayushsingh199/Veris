"""Typed view models rendered by report templates. See `report.ReportViewModel`."""

from __future__ import annotations

from veris.reporting.view_models.badges import Badge, BadgeVariant
from veris.reporting.view_models.charts import ChartSection, RenderedChart
from veris.reporting.view_models.report import ReportViewModel
from veris.reporting.view_models.sections import (
    ArtifactFileVM,
    ArtifactSection,
    MetricRowVM,
    MetricSection,
    OverviewSection,
    PredictionRowVM,
    PredictionSection,
    RegressionSection,
    RuleResultRowVM,
    RuleResultsSection,
    RunMetadataSection,
    StorageMetadataSection,
    TimelineEntryVM,
    TimelineSection,
)

__all__ = [
    "ArtifactFileVM",
    "ArtifactSection",
    "Badge",
    "BadgeVariant",
    "ChartSection",
    "MetricRowVM",
    "MetricSection",
    "OverviewSection",
    "PredictionRowVM",
    "PredictionSection",
    "RegressionSection",
    "RenderedChart",
    "ReportViewModel",
    "RuleResultRowVM",
    "RuleResultsSection",
    "RunMetadataSection",
    "StorageMetadataSection",
    "TimelineEntryVM",
    "TimelineSection",
]
