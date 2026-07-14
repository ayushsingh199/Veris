"""`GET /metrics`: Prometheus text exposition, unversioned and unauthenticated.

Matches the standard Prometheus scrape convention — deliberately outside
`/api/v1` and outside `require_authentication`, the same way `/health` is.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request, Response

from veris.api.metrics import render_metrics

_LOGGER = logging.getLogger(__name__)

router = APIRouter(tags=["observability"])


@router.get("/metrics", summary="Prometheus metrics")
async def get_metrics_endpoint(request: Request) -> Response:
    """Render this app instance's metrics in Prometheus text exposition format.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        A `Response` with the Prometheus-compatible metrics body.
    """
    body, content_type = render_metrics(request.app.state.metrics_registry)
    return Response(content=body, media_type=content_type)
