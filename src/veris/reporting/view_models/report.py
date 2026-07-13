"""`ReportViewModel`: the single object every report template renders.

Templates receive only this model (see `veris.reporting.renderer`) — never
`EvaluationResult`, `RegressionResult`, or any other domain model directly.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from veris.reporting.view_models.charts import ChartSection
from veris.reporting.view_models.sections import (
    ArtifactSection,
    MetricSection,
    OverviewSection,
    PredictionSection,
    RegressionSection,
    RuleResultsSection,
    RunMetadataSection,
    StorageMetadataSection,
    TimelineSection,
)


class ReportViewModel(BaseModel):
    """The complete, presentation-ready contents of one evaluation report."""

    model_config = ConfigDict(frozen=True)

    generated_at_display: str
    overview: OverviewSection
    metrics: MetricSection
    regression: RegressionSection | None = None
    rule_results: RuleResultsSection | None = None
    predictions: PredictionSection
    artifacts: ArtifactSection | None = None
    run_metadata: RunMetadataSection
    timeline: TimelineSection | None = None
    storage_metadata: StorageMetadataSection | None = None
    charts: ChartSection
