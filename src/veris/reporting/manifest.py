"""Builds the `ReportManifest` describing a generated report's contents.

Kept separate from `models.py` (which defines the `ReportManifest` shape
itself) so the "what sections/charts actually made it in" logic has one
home, reusable by every exporter without re-deriving it.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.reporting.models import ReportManifest, ReportRequest
from veris.reporting.view_models.report import ReportViewModel

_LOGGER = logging.getLogger(__name__)

REPORT_SCHEMA_VERSION = 1
REPORT_VERSION = 1

_OPTIONAL_SECTION_NAMES = (
    "regression",
    "rule_results",
    "artifacts",
    "timeline",
    "storage_metadata",
)
_ALWAYS_PRESENT_SECTION_NAMES = ("overview", "metrics", "predictions", "run_metadata")


def build_report_manifest(request: ReportRequest, view_model: ReportViewModel) -> ReportManifest:
    """Build the manifest describing what a generated report contains.

    Args:
        request: The report request the view model was built from.
        view_model: The fully built `ReportViewModel`.

    Returns:
        The populated `ReportManifest`.
    """
    included_sections = list(_ALWAYS_PRESENT_SECTION_NAMES) + [
        name for name in _OPTIONAL_SECTION_NAMES if getattr(view_model, name) is not None
    ]
    chart_versions = {name: chart.version for name, chart in view_model.charts.charts.items()}
    manifest = ReportManifest(
        run_id=request.result.run_id,
        generated_at=datetime.now(UTC),
        schema_version=REPORT_SCHEMA_VERSION,
        report_version=REPORT_VERSION,
        included_sections=included_sections,
        chart_versions=chart_versions,
    )
    _LOGGER.info(
        "Built report manifest: run_id=%s sections=%d charts=%d",
        manifest.run_id,
        len(included_sections),
        len(chart_versions),
    )
    return manifest
