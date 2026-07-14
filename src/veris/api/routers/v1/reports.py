"""Report resource endpoints: metadata, and the rendered HTML download."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_report_service
from veris.api.schemas.reports import ReportResponse
from veris.api.services.report_service import ReportService

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/reports", tags=["reports"], dependencies=[Depends(require_authentication)]
)


@router.get("/{run_id}", response_model=ReportResponse, summary="Get a run's report metadata")
async def get_report(
    run_id: str, service: ReportService = Depends(get_report_service)
) -> ReportResponse:
    """Build (or rebuild) a run's report and return its metadata.

    Args:
        run_id: The run to report on.
        service: Injected `ReportService`.

    Returns:
        The `ReportResponse`. The rendered HTML itself is served from
        `download_url`, not embedded here.
    """
    _view_model, manifest, _html = service.build_report(run_id)
    return ReportResponse(
        run_id=run_id,
        generated_at=manifest.generated_at,
        included_sections=manifest.included_sections,
        chart_count=len(manifest.chart_versions),
        download_url=f"/api/v1/reports/{run_id}/download",
    )


@router.get(
    "/{run_id}/download",
    response_class=HTMLResponse,
    summary="Download the rendered HTML report",
)
async def download_report(
    run_id: str, service: ReportService = Depends(get_report_service)
) -> HTMLResponse:
    """Return a run's rendered HTML report.

    Args:
        run_id: The run to report on.
        service: Injected `ReportService`.

    Returns:
        A previously cached report if one was generated in the
        background (Part J), otherwise one built fresh for this request.
    """
    cached_html = service.get_cached_html(run_id)
    if cached_html is not None:
        return HTMLResponse(content=cached_html)
    _view_model, _manifest, html = service.build_report(run_id)
    return HTMLResponse(content=html)
