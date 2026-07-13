"""Input and manifest models for the reporting layer.

`ReportRequest` bundles everything `ReportBuilder` needs — plain domain
models already produced by `veris.evaluation` and `veris.regression`.
Nothing here ever touches a `RunStore`, a filesystem path, or SQLAlchemy:
whoever constructs a `ReportRequest` is responsible for loading that data
first, keeping the reporting layer backend-agnostic.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from veris.evaluation.results import ArtifactManifest, EvaluationResult
from veris.regression.models import RunMetadata
from veris.regression.reports import RegressionResult, RegressionSummary

ReportFormat = Literal["html", "json", "markdown"]


class ReportRequest(BaseModel):
    """Everything needed to build one report for one evaluation run."""

    model_config = ConfigDict(frozen=True)

    result: EvaluationResult = Field(..., description="The run to report on.")
    regression: RegressionResult | None = Field(
        default=None, description="A baseline-vs-candidate comparison for this run, if any."
    )
    run_metadata: RunMetadata | None = Field(
        default=None, description="Lightweight metadata for this run, if available from a store."
    )
    artifact_manifest: ArtifactManifest | None = Field(
        default=None, description="Where this run's artifacts are stored, if known."
    )
    history: list[RunMetadata] = Field(
        default_factory=list,
        description="Prior runs for the same task, oldest to newest, for trend charts.",
    )
    comparison_history: list[RegressionSummary] = Field(
        default_factory=list,
        description="Prior comparisons for the same task, oldest to newest, for regression charts.",
    )


class ReportManifest(BaseModel):
    """Describes what a generated report contains, for future PDF export and tooling."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(..., description="The run this report was generated for.")
    generated_at: datetime = Field(..., description="When the report was generated.")
    schema_version: int = Field(
        ..., description="The report manifest's own schema version (not the run's storage schema)."
    )
    report_version: int = Field(
        ..., description="The ReportBuilder/renderer output format version."
    )
    included_sections: list[str] = Field(
        ..., description="Names of every section populated in this report."
    )
    chart_versions: dict[str, str] = Field(
        default_factory=dict, description="chart_name -> version, for every chart rendered."
    )

    @field_validator("run_id")
    @classmethod
    def _reject_blank(cls, value: str) -> str:
        """Reject a blank run_id.

        Args:
            value: The raw `run_id` field value.

        Returns:
            The validated value.

        Raises:
            ValueError: If the value is blank.
        """
        if not value.strip():
            raise ValueError("run_id must not be blank")
        return value

    @field_validator("generated_at")
    @classmethod
    def _validate_timestamp(cls, value: datetime) -> datetime:
        """Ensure the timestamp is timezone-aware.

        Args:
            value: The parsed `generated_at` datetime.

        Returns:
            The validated datetime, unmodified.

        Raises:
            ValueError: If the datetime has no UTC offset (naive timestamp).
        """
        if value.tzinfo is None:
            raise ValueError("generated_at must be timezone-aware (include a UTC offset)")
        return value
