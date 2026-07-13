"""Independent section builders: pure functions from domain models to section view models.

Each function is self-contained and independently testable; adding a new
section is a new file plus one call in `ReportBuilder.build()` — no
existing builder changes.
"""

from __future__ import annotations

from veris.reporting.sections.artifacts import build_artifact_section
from veris.reporting.sections.metrics import build_metric_section
from veris.reporting.sections.overview import build_overview_section
from veris.reporting.sections.predictions import build_prediction_section
from veris.reporting.sections.regression import build_regression_section
from veris.reporting.sections.rule_results import build_rule_results_section
from veris.reporting.sections.run_metadata import build_run_metadata_section
from veris.reporting.sections.storage_metadata import build_storage_metadata_section
from veris.reporting.sections.timeline import build_timeline_section

__all__ = [
    "build_artifact_section",
    "build_metric_section",
    "build_overview_section",
    "build_prediction_section",
    "build_regression_section",
    "build_rule_results_section",
    "build_run_metadata_section",
    "build_storage_metadata_section",
    "build_timeline_section",
]
