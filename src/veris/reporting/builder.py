"""`ReportBuilder`: transforms a `ReportRequest` into a `ReportViewModel`.

The only class in `veris.reporting` that touches domain models
(`EvaluationResult`, `RegressionResult`, `RunMetadata`, `ArtifactManifest`)
directly — it composes the independent section and chart builders into one
view model. Templates never see this class's inputs, only its output.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.reporting.charts import build_chart_section
from veris.reporting.formatting import format_datetime
from veris.reporting.models import ReportRequest
from veris.reporting.sections import (
    build_artifact_section,
    build_metric_section,
    build_overview_section,
    build_prediction_section,
    build_regression_section,
    build_rule_results_section,
    build_run_metadata_section,
    build_storage_metadata_section,
    build_timeline_section,
)
from veris.reporting.view_models.report import ReportViewModel

_LOGGER = logging.getLogger(__name__)


class ReportBuilder:
    """Builds a `ReportViewModel` from already-computed evaluation/regression data."""

    def build(self, request: ReportRequest) -> ReportViewModel:
        """Transform a `ReportRequest` into a complete `ReportViewModel`.

        Args:
            request: The domain data to report on. Never recomputed or
                re-validated here — every section builder trusts its inputs
                exactly as `EvaluationRunner`/`RegressionEngine`/`RunStore`
                produced them.

        Returns:
            The populated `ReportViewModel`, ready to hand to `HtmlRenderer`
            or any exporter.
        """
        _LOGGER.info(
            "Building report: run_id=%s has_regression=%s history=%d",
            request.result.run_id,
            request.regression is not None,
            len(request.history),
        )
        view_model = ReportViewModel(
            generated_at_display=format_datetime(datetime.now(UTC)),
            overview=build_overview_section(request.result, request.regression),
            metrics=build_metric_section(request.result, request.regression),
            regression=build_regression_section(request.regression),
            rule_results=build_rule_results_section(request.regression),
            predictions=build_prediction_section(request.result, request.regression),
            artifacts=build_artifact_section(request.artifact_manifest),
            run_metadata=build_run_metadata_section(request.result, request.run_metadata),
            timeline=build_timeline_section(request.history),
            storage_metadata=build_storage_metadata_section(request.run_metadata),
            charts=build_chart_section(request),
        )
        _LOGGER.info("Built report: run_id=%s", request.result.run_id)
        return view_model
