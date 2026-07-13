"""Tests for `HtmlRenderer`: standalone HTML generation and validity."""

from __future__ import annotations

from html.parser import HTMLParser

from tests.reporting.conftest import make_history, make_result
from veris.reporting.builder import ReportBuilder
from veris.reporting.manifest import build_report_manifest
from veris.reporting.models import ReportRequest
from veris.reporting.renderer import HtmlRenderer


class _StrictHtmlChecker(HTMLParser):
    """Raises if the parser reports malformed markup."""

    def error(self, message: str) -> None:  # pragma: no cover - only invoked on malformed HTML
        raise ValueError(message)


def _build(request: ReportRequest) -> str:
    view_model = ReportBuilder().build(request)
    manifest = build_report_manifest(request, view_model)
    return HtmlRenderer().render(view_model, manifest)


def test_render_produces_well_formed_standalone_html() -> None:
    """The rendered document parses without HTML errors and has no external asset refs."""
    html = _build(ReportRequest(result=make_result("run-1")))

    _StrictHtmlChecker().feed(html)  # raises on malformed markup
    assert html.strip().startswith("<!doctype html>")
    assert "<style>" in html
    assert "<script>" in html
    assert "http://" not in html
    assert "https://" not in html
    assert "cdn." not in html.lower()


def test_render_includes_run_identity_and_manifest_footer() -> None:
    """The document embeds the run id and manifest details somewhere visible."""
    html = _build(ReportRequest(result=make_result("run-abc")))
    assert "run-abc" in html
    assert "report schema v" in html


def test_render_omits_plotlyjs_bundle_when_no_charts() -> None:
    """With nothing to chart, the multi-MB Plotly.js bundle is never embedded."""
    html = _build(ReportRequest(result=make_result("run-1")))
    assert "Plotly.newPlot" not in html
    assert len(html) < 200_000


def test_render_includes_plotlyjs_bundle_once_when_charts_present() -> None:
    """With chart data available, Plotly.js is embedded exactly once, before any chart script."""
    request = ReportRequest(result=make_result("run-5"), history=make_history(5))
    html = _build(request)

    # The bundle's own header comment is a reliable one-per-document marker.
    assert html.count("plotly.js v") == 1
    plotly_lib_index = html.index("plotly.js v")
    first_chart_script_index = html.index("Plotly.newPlot(")
    assert plotly_lib_index < first_chart_script_index
