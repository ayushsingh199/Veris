"""Tests for `veris.observability.tracing`."""

from __future__ import annotations

import logging

import pytest

from veris.observability.tracing import LoggingTracer


def test_start_span_yields_control_to_the_traced_block() -> None:
    """The context manager's body actually runs."""
    tracer = LoggingTracer()
    ran = False
    with tracer.start_span("test.span"):
        ran = True
    assert ran is True


def test_start_span_logs_start_and_finish(caplog: pytest.LogCaptureFixture) -> None:
    """Entering and exiting a span logs a start (debug) and finish (info) record."""
    caplog.set_level(logging.DEBUG, logger="veris.observability.tracing")
    with LoggingTracer().start_span("test.span", correlation_id="job-1"):
        pass
    messages = [record.getMessage() for record in caplog.records]
    assert any("Span started" in message for message in messages)
    assert any("Span finished" in message for message in messages)


def test_start_span_propagates_exceptions_from_the_traced_block() -> None:
    """A span still propagates an exception raised inside the traced block."""
    tracer = LoggingTracer()
    with pytest.raises(ValueError, match="boom"), tracer.start_span("test.span"):
        raise ValueError("boom")


def test_start_span_accepts_a_correlation_id() -> None:
    """A correlation_id can be passed without error."""
    tracer = LoggingTracer()
    with tracer.start_span("test.span", correlation_id="job-123"):
        pass
