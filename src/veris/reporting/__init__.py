"""HTML reporting and visualization: turns evaluation/regression data into a dashboard.

`ReportBuilder` transforms a `ReportRequest` (plain `EvaluationResult` /
`RegressionResult` / `RunMetadata` / `ArtifactManifest` data — never a live
`RunStore`) into a `ReportViewModel`; `HtmlRenderer` and the `exporters`
package turn that view model into HTML, JSON, or Markdown. Nothing here
recomputes a metric or a regression rule — Phase 5/6/7 already did that.
"""

from __future__ import annotations

import logging

from veris.reporting.builder import ReportBuilder
from veris.reporting.exceptions import ReportingError, UnsupportedExportFormatError
from veris.reporting.exporters import export_report, list_export_formats, register_exporter
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportFormat, ReportManifest, ReportRequest
from veris.reporting.renderer import HtmlRenderer
from veris.reporting.view_models.report import ReportViewModel

_LOGGER = logging.getLogger(__name__)

__all__ = [
    "HtmlRenderer",
    "ReportBuilder",
    "ReportFormat",
    "ReportManifest",
    "ReportRequest",
    "ReportViewModel",
    "ReportingError",
    "UnsupportedExportFormatError",
    "build_report_manifest",
    "create_default_report_builder",
    "export_report",
    "list_export_formats",
    "register_exporter",
]


def create_default_report_builder() -> ReportBuilder:
    """Compose a ready-to-use `ReportBuilder`.

    `ReportBuilder` has no configuration or external dependencies — this
    factory exists for consistency with every other `create_default_*`
    composition root in Veris (`create_default_prompt_loader`,
    `create_default_dataset_loader`, `create_default_classifier`,
    `create_default_regression_engine`, `create_default_run_store`).

    Returns:
        A `ReportBuilder`.
    """
    _LOGGER.debug("Created default report builder")
    return ReportBuilder()
