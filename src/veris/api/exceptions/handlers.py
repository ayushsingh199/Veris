"""Maps every exception a request can raise into a consistent `ErrorResponse` JSON body.

Registered once, in `create_app()`. Nothing here ever includes a Python
stack trace in the response — unexpected failures are logged server-side
(`_LOGGER.exception`) and returned as a generic message instead (Part H).
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from veris.api.auth.exceptions import AuthenticationError
from veris.api.exceptions.api_exceptions import APIError
from veris.api.schemas.common import ErrorResponse
from veris.evaluation.exceptions import ArtifactNotFoundError, TaskNotRegisteredError
from veris.golden_dataset.exceptions import DatasetNotFoundError
from veris.llm.exceptions import ProviderNotRegisteredError
from veris.prompts.exceptions import PromptNotFoundError
from veris.regression.exceptions import BaselineNotFoundError, UnknownSeverityError
from veris.storage.exceptions import (
    ComparisonNotFoundInStoreError,
    DuplicateRunError,
    RunNotFoundInStoreError,
    StorageError,
)

_LOGGER = logging.getLogger(__name__)

_NOT_FOUND_EXCEPTIONS = (
    RunNotFoundInStoreError,
    ComparisonNotFoundInStoreError,
    ArtifactNotFoundError,
    DatasetNotFoundError,
    PromptNotFoundError,
    BaselineNotFoundError,
)
_BAD_REQUEST_EXCEPTIONS = (TaskNotRegisteredError, ProviderNotRegisteredError, UnknownSeverityError)


def _error_response(
    request: Request,
    *,
    status_code: int,
    error_code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    """Build the consistent JSON error body every handler returns.

    Args:
        request: The current request, used to read the correlated request id.
        status_code: The HTTP status code to respond with.
        error_code: A stable, machine-readable error identifier.
        message: A human-readable explanation.
        details: Additional structured context, if any.

    Returns:
        A `JSONResponse` shaped as `ErrorResponse`.
    """
    request_id = getattr(request.state, "request_id", None)
    body = ErrorResponse(
        error_code=error_code, message=message, details=details or {}, request_id=request_id
    )
    return JSONResponse(status_code=status_code, content=body.model_dump(mode="json"))


def register_exception_handlers(app: FastAPI) -> None:
    """Register every exception handler on `app`.

    Args:
        app: The FastAPI application to register handlers on.
    """

    @app.exception_handler(APIError)
    async def _handle_api_error(request: Request, exc: APIError) -> JSONResponse:
        """Handle a typed `APIError` raised by a router or service."""
        return _error_response(
            request,
            status_code=exc.status_code,
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
        )

    @app.exception_handler(AuthenticationError)
    async def _handle_authentication_error(
        request: Request, exc: AuthenticationError
    ) -> JSONResponse:
        """Handle a failed authentication attempt."""
        return _error_response(
            request,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="unauthorized",
            message=str(exc),
        )

    async def _handle_not_found(request: Request, exc: Exception) -> JSONResponse:
        """Handle every internal 'no such resource' exception as a 404."""
        return _error_response(
            request, status_code=status.HTTP_404_NOT_FOUND, error_code="not_found", message=str(exc)
        )

    for not_found_exc_class in _NOT_FOUND_EXCEPTIONS:
        app.add_exception_handler(not_found_exc_class, _handle_not_found)

    @app.exception_handler(DuplicateRunError)
    async def _handle_duplicate_run(request: Request, exc: DuplicateRunError) -> JSONResponse:
        """Handle an attempt to persist a run id that already exists."""
        return _error_response(
            request, status_code=status.HTTP_409_CONFLICT, error_code="conflict", message=str(exc)
        )

    async def _handle_bad_request(request: Request, exc: Exception) -> JSONResponse:
        """Handle a request naming an unregistered task, provider, or severity."""
        return _error_response(
            request,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="bad_request",
            message=str(exc),
        )

    for bad_request_exc_class in _BAD_REQUEST_EXCEPTIONS:
        app.add_exception_handler(bad_request_exc_class, _handle_bad_request)

    @app.exception_handler(StorageError)
    async def _handle_storage_error(request: Request, exc: StorageError) -> JSONResponse:
        """Handle a lower-level persistence failure not covered by a more specific handler."""
        _LOGGER.exception("Unhandled storage error")
        return _error_response(
            request,
            status_code=status.HTTP_502_BAD_GATEWAY,
            error_code="storage_error",
            message="The persistent storage backend failed to complete this request.",
        )

    @app.exception_handler(RequestValidationError)
    async def _handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Handle a request body/query/path failing schema validation."""
        return _error_response(
            request,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="validation_error",
            message="Request validation failed.",
            details={"errors": jsonable_encoder(exc.errors())},
        )

    @app.exception_handler(StarletteHTTPException)
    async def _handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        """Reshape FastAPI/Starlette's own HTTPException into the consistent error body."""
        return _error_response(
            request, status_code=exc.status_code, error_code="http_error", message=str(exc.detail)
        )

    @app.exception_handler(Exception)
    async def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        """Handle anything else: log the full traceback, never return it to the caller."""
        _LOGGER.exception("Unhandled exception while processing request")
        return _error_response(
            request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="internal_error",
            message="An unexpected error occurred.",
        )
