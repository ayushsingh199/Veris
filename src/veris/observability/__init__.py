"""Observability: tracing hooks and runtime diagnostics (Phase 12 Part D).

Structured logging (`veris.logging_config`), Prometheus metrics
(`veris.api.metrics`), request correlation ids (`RequestIDMiddleware`),
and the liveness/readiness/version endpoints (Phase 11) already exist —
this package adds the two pieces Phase 11 didn't need: lightweight
tracing spans and standalone runtime diagnostics.
"""

from __future__ import annotations

from veris.observability.diagnostics import DiagnosticCheck, run_diagnostics
from veris.observability.tracing import LoggingTracer, Tracer

__all__ = [
    "DiagnosticCheck",
    "LoggingTracer",
    "Tracer",
    "run_diagnostics",
]
