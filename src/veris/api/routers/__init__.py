"""Every router this API exposes: versioned `/api/v1` resources, plus unversioned `/metrics`."""

from __future__ import annotations

from fastapi import APIRouter

from veris.api.routers import metrics
from veris.api.routers.v1 import router as v1_router
from veris.api.schemas.common import ErrorResponse

_COMMON_ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
    401: {"model": ErrorResponse, "description": "Missing or invalid credentials."},
    404: {"model": ErrorResponse, "description": "The requested resource was not found."},
    422: {"model": ErrorResponse, "description": "Request validation failed."},
    500: {"model": ErrorResponse, "description": "An unexpected error occurred."},
}

api_router = APIRouter()
api_router.include_router(v1_router, prefix="/api/v1", responses=_COMMON_ERROR_RESPONSES)
api_router.include_router(metrics.router)

__all__ = ["api_router"]
