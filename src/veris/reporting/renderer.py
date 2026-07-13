"""`HtmlRenderer`: turns a `ReportViewModel` into one standalone HTML document.

CSS, JS, and (when charts are present) the Plotly.js bundle are all
inlined directly into the document — no CDN, no external `<link>`/`<script
src>` — so the resulting file is portable: it can be emailed, opened from
disk, or served from a bucket with zero other assets.
"""

from __future__ import annotations

import logging
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from veris.reporting.models import ReportManifest
from veris.reporting.view_models.report import ReportViewModel

_LOGGER = logging.getLogger(__name__)
_PACKAGE_DIR = Path(__file__).parent


class HtmlRenderer:
    """Renders a `ReportViewModel` to a standalone HTML string via Jinja2."""

    def __init__(self) -> None:
        """Initialize the renderer: load the Jinja2 environment and static assets."""
        self._env = Environment(
            loader=FileSystemLoader(_PACKAGE_DIR / "templates"),
            autoescape=select_autoescape(["html"]),
        )
        self._css = (_PACKAGE_DIR / "static" / "report.css").read_text(encoding="utf-8")
        self._js = (_PACKAGE_DIR / "static" / "report.js").read_text(encoding="utf-8")

    def render(self, view_model: ReportViewModel, manifest: ReportManifest) -> str:
        """Render a complete, standalone HTML report.

        Args:
            view_model: The report content to render.
            manifest: The manifest describing this report, shown in the footer.

        Returns:
            A complete HTML document as a string.
        """
        plotly_js = _get_plotlyjs() if view_model.charts.charts else ""
        template = self._env.get_template("report.html")
        html = template.render(
            report=view_model, manifest=manifest, css=self._css, js=self._js, plotly_js=plotly_js
        )
        _LOGGER.info("Rendered HTML report: run_id=%s bytes=%d", manifest.run_id, len(html))
        return html


def _get_plotlyjs() -> str:
    """Return the full Plotly.js library source, for one-time inline embedding.

    Returns:
        The Plotly.js bundle as a string.
    """
    from plotly.offline import get_plotlyjs

    return str(get_plotlyjs())
