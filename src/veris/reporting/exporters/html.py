"""HTML export: delegates entirely to `HtmlRenderer`."""

from __future__ import annotations

from veris.reporting.exporters.registry import register_exporter
from veris.reporting.models import ReportManifest
from veris.reporting.renderer import HtmlRenderer
from veris.reporting.view_models.report import ReportViewModel


def export_html(view_model: ReportViewModel, manifest: ReportManifest) -> str:
    """Render a report as a standalone HTML document.

    Args:
        view_model: The report content to export.
        manifest: The manifest describing this report.

    Returns:
        A complete HTML document as a string.
    """
    return HtmlRenderer().render(view_model, manifest)


register_exporter("html", export_html)
