"""Typed API exceptions: the only exceptions a router/service should raise directly.

Framework-agnostic — each carries an HTTP `status_code` and a stable
`error_code`, but neither is a FastAPI/Starlette type. Only
`veris.api.exceptions.handlers` translates these (and internal Veris
exceptions) into an actual HTTP response.
"""

from __future__ import annotations

from typing import Any


class APIError(Exception):
    """Base class for all typed API errors."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        """Initialize the error.

        Args:
            message: A human-readable explanation of the failure.
            details: Additional structured context for the response body.
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}


class NotFoundAPIError(APIError):
    """Raised when a requested resource does not exist."""

    status_code = 404
    error_code = "not_found"


class ConflictAPIError(APIError):
    """Raised when a request conflicts with the resource's current state."""

    status_code = 409
    error_code = "conflict"


class ServiceUnavailableAPIError(APIError):
    """Raised when an endpoint needs a backend (RunStore, dispatcher, ...) that isn't configured."""

    status_code = 503
    error_code = "service_unavailable"
