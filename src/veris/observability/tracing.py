"""`Tracer`: a lightweight tracing-hook port.

Not a full OpenTelemetry integration — Veris has no distributed tracing
backend today — but a real, usable seam: `LoggingTracer` logs each span's
start and duration (correlated by request id where available), and a
future OpenTelemetry-backed `Tracer` could implement this exact port
without touching a single call site.
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager

_LOGGER = logging.getLogger(__name__)


class Tracer(ABC):
    """Times and correlates named operations ("spans")."""

    @abstractmethod
    def start_span(
        self, name: str, *, correlation_id: str | None = None
    ) -> AbstractContextManager[None]:
        """Return a context manager that times one named operation.

        Args:
            name: A short, stable name for the operation, e.g. `'evaluation.run'`.
            correlation_id: An id (e.g. a request id or job id) to correlate
                this span with the request/job it belongs to.

        Returns:
            A context manager; entering it starts the span, exiting it
            (even via an exception) ends it.
        """
        raise NotImplementedError


class LoggingTracer(Tracer):
    """The zero-config `Tracer`: logs span start/end with elapsed duration."""

    def start_span(
        self, name: str, *, correlation_id: str | None = None
    ) -> AbstractContextManager[None]:
        """Return a context manager that logs one named operation's duration.

        Args:
            name: A short, stable name for the operation.
            correlation_id: An id to correlate this span with, if any.

        Returns:
            A context manager logging the span's start and completion.
        """
        return self._span(name, correlation_id=correlation_id)

    @contextmanager
    def _span(self, name: str, *, correlation_id: str | None = None) -> Iterator[None]:
        """Time one span, logging its start and completion.

        Args:
            name: The span's name.
            correlation_id: An id to correlate this span with, if any.

        Yields:
            Control to the traced block.
        """
        start = time.perf_counter()
        _LOGGER.debug("Span started: name=%s correlation_id=%s", name, correlation_id)
        try:
            yield
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            _LOGGER.info(
                "Span finished: name=%s correlation_id=%s duration_ms=%.2f",
                name,
                correlation_id,
                duration_ms,
            )
