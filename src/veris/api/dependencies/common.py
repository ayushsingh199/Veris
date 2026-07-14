"""DI provider for the `ResourceMetadata` embedded in API responses."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import Request

from veris.api.schemas.common import ResourceMetadata


def get_resource_metadata(request: Request) -> ResourceMetadata:
    """Build the `ResourceMetadata` for the current request.

    Args:
        request: The current request, used to read `request.state.request_id`.

    Returns:
        A `ResourceMetadata` correlating this response with server logs.
    """
    request_id = getattr(request.state, "request_id", None)
    return ResourceMetadata(request_id=request_id, generated_at=datetime.now(UTC))
