"""Self-registering report exporters: HTML, JSON, and Markdown today.

Importing this package registers all three formats (each module calls
`register_exporter()` at import time). Adding PDF later means adding
`exporters/pdf.py` with its own `register_exporter("pdf", ...)` call and
importing it here — `export_report()` itself never changes.
"""

from __future__ import annotations

from veris.reporting.exporters.html import export_html
from veris.reporting.exporters.json_export import export_json
from veris.reporting.exporters.markdown import export_markdown
from veris.reporting.exporters.registry import export_report, list_export_formats, register_exporter

__all__ = [
    "export_html",
    "export_json",
    "export_markdown",
    "export_report",
    "list_export_formats",
    "register_exporter",
]
