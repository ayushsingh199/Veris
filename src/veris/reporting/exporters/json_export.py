"""JSON export: the full view model and manifest, machine-readable."""

from __future__ import annotations

import json
import logging

from veris.reporting.exporters.registry import register_exporter
from veris.reporting.models import ReportManifest
from veris.reporting.view_models.report import ReportViewModel

_LOGGER = logging.getLogger(__name__)


def export_json(view_model: ReportViewModel, manifest: ReportManifest) -> str:
    """Render a report as a pretty-printed JSON document.

    Args:
        view_model: The report content to export.
        manifest: The manifest describing this report.

    Returns:
        A JSON document containing the manifest and the full view model.
    """
    payload = {
        "manifest": manifest.model_dump(mode="json"),
        "report": view_model.model_dump(mode="json"),
    }
    document = json.dumps(payload, indent=2)
    _LOGGER.info("Exported report to JSON: run_id=%s bytes=%d", manifest.run_id, len(document))
    return document


register_exporter("json", export_json)
