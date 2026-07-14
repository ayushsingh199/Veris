"""Shared API schema building blocks: errors, pagination, metadata.

Every model in `veris.api.schemas` is a dedicated API contract type —
never an internal domain model (`RunMetadata`, `RegressionResult`, ...)
exposed directly. Evolving those domain models never breaks a client,
because the router always maps through one of these instead.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

ItemT = TypeVar("ItemT")


class ErrorResponse(BaseModel):
    """The consistent JSON shape every API error is returned as (Part H)."""

    model_config = ConfigDict(frozen=True)

    error_code: str = Field(..., description="A stable, machine-readable error identifier.")
    message: str = Field(..., description="A human-readable explanation of the failure.")
    details: dict[str, Any] = Field(
        default_factory=dict, description="Additional structured context, if any."
    )
    request_id: str | None = Field(
        default=None, description="Correlates this error with server-side logs."
    )


class PaginationParams(BaseModel):
    """Query parameters accepted by every list endpoint."""

    model_config = ConfigDict(frozen=True)

    limit: int = Field(default=50, ge=1, le=500, description="Maximum items to return.")
    offset: int = Field(default=0, ge=0, description="Items to skip before collecting results.")


class PaginatedResponse(BaseModel, Generic[ItemT]):
    """A page of results, plus enough metadata to know whether more exist."""

    model_config = ConfigDict(frozen=True)

    items: list[ItemT] = Field(..., description="This page's items.")
    total: int = Field(..., description="Total items matching the query, across all pages.")
    limit: int = Field(..., description="The page size that was requested.")
    offset: int = Field(..., description="The offset that was requested.")


class ResourceMetadata(BaseModel):
    """Bookkeeping attached to a response so it can be correlated with server logs."""

    model_config = ConfigDict(frozen=True)

    request_id: str | None = Field(
        default=None, description="This request's id, echoed from the X-Request-ID header."
    )
    generated_at: datetime = Field(..., description="When this response was generated.")
