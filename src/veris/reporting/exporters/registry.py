"""Export format registry: name -> function producing a report string.

Mirrors the self-registering pattern already used for LLM providers, task
handlers, metrics, and regression rules. Adding a new export format (e.g.
PDF) is a new module calling `register_exporter()`, imported from
`exporters/__init__.py` — no change here.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from veris.reporting.exceptions import UnsupportedExportFormatError
from veris.reporting.models import ReportManifest
from veris.reporting.view_models.report import ReportViewModel

_LOGGER = logging.getLogger(__name__)

Exporter = Callable[[ReportViewModel, ReportManifest], str]
_EXPORTERS: dict[str, Exporter] = {}


def register_exporter(name: str, exporter: Exporter) -> None:
    """Register an exporter function under a format name.

    Args:
        name: The format name, e.g. `'html'`.
        exporter: A function taking `(view_model, manifest)` and returning
            the rendered report as a string.

    Raises:
        ValueError: If `name` is blank.
    """
    if not name or not name.strip():
        raise ValueError("exporter name must not be blank")
    if name in _EXPORTERS:
        _LOGGER.warning("Overwriting existing exporter for format: %s", name)
    _LOGGER.info("Registering exporter: %s", name)
    _EXPORTERS[name] = exporter


def export_report(format_name: str, view_model: ReportViewModel, manifest: ReportManifest) -> str:
    """Render a report in a given format.

    Args:
        format_name: A registered format name, e.g. `'html'`, `'json'`, `'markdown'`.
        view_model: The report content to export.
        manifest: The manifest describing this report.

    Returns:
        The rendered report as a string.

    Raises:
        UnsupportedExportFormatError: If `format_name` has no registered exporter.
    """
    try:
        exporter = _EXPORTERS[format_name]
    except KeyError as exc:
        _LOGGER.error(
            "Unknown export format requested: %s (known: %s)", format_name, sorted(_EXPORTERS)
        )
        raise UnsupportedExportFormatError(
            f"Unknown export format {format_name!r}. Known formats: {sorted(_EXPORTERS)}"
        ) from exc
    return exporter(view_model, manifest)


def list_export_formats() -> list[str]:
    """Return every registered export format name, sorted.

    Returns:
        The registered format names.
    """
    return sorted(_EXPORTERS)
