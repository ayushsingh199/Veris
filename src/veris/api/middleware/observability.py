"""`ObservabilityMiddleware`: structured request logging, timing, and Prometheus metrics.

Combines Part G's "structured logging" and "request timing" into one
middleware — both need the same before/after timestamps, and both update
from the same request/response pair, so splitting them would mean two
middlewares independently re-measuring the same span.
"""

from __future__ import annotations

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from veris.api.metrics import Metrics

_LOGGER = logging.getLogger(__name__)
_SERVER_ERROR_THRESHOLD = 500


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Logs every request's outcome and records Prometheus metrics for it."""

    def __init__(self, app: ASGIApp, *, metrics: Metrics) -> None:
        """Initialize the middleware.

        Args:
            app: The wrapped ASGI application.
            metrics: The app's Prometheus metric bundle to record into.
        """
        super().__init__(app)
        self._metrics = metrics

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Time the request, log its outcome, and update metrics.

        Args:
            request: The incoming request.
            call_next: The next handler in the middleware chain.

        Returns:
            The response, with an `X-Process-Time` header added.

        Raises:
            Exception: Any exception from `call_next` is recorded as a
                failure and re-raised unchanged for the exception
                handlers (or `ExceptionTranslationMiddleware`) to convert.
        """
        method = request.method
        path = request.url.path
        started = time.perf_counter()

        try:
            response = await call_next(request)
        except Exception:
            self._record(method, path, started, status_code=None)
            _LOGGER.exception("Request failed: method=%s path=%s", method, path)
            raise

        self._record(method, path, started, status_code=response.status_code)
        response.headers["X-Process-Time"] = f"{time.perf_counter() - started:.4f}"
        request_id = getattr(request.state, "request_id", None)
        _LOGGER.info(
            "Request completed: method=%s path=%s status_code=%d request_id=%s",
            method,
            path,
            response.status_code,
            request_id,
        )
        return response

    def _record(self, method: str, path: str, started: float, *, status_code: int | None) -> None:
        """Record this request's duration and outcome into the metric bundle.

        Args:
            method: The HTTP method.
            path: The request path.
            started: The `time.perf_counter()` value when the request began.
            status_code: The response status code, or None if the request raised.
        """
        duration = time.perf_counter() - started
        self._metrics.request_duration_seconds.labels(method=method, path=path).observe(duration)
        if status_code is not None:
            self._metrics.requests_total.labels(
                method=method, path=path, status_code=str(status_code)
            ).inc()
        if status_code is None or status_code >= _SERVER_ERROR_THRESHOLD:
            self._metrics.requests_failed_total.labels(method=method, path=path).inc()
