"""Prometheus-compatible metrics (Part K).

A dedicated `CollectorRegistry` per app instance is used instead of
`prometheus_client`'s default global `REGISTRY` — constructing the app
more than once in the same process (every test does this) would
otherwise raise 'Duplicated timeseries in CollectorRegistry' the second
time a metric with the same name is registered.
"""

from __future__ import annotations

from dataclasses import dataclass

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)


@dataclass(frozen=True)
class Metrics:
    """Every metric this API tracks, bound to one `CollectorRegistry`."""

    requests_total: Counter
    request_duration_seconds: Histogram
    requests_failed_total: Counter
    active_evaluations: Gauge


def create_metrics(registry: CollectorRegistry) -> Metrics:
    """Build every tracked metric, registered against `registry`.

    Args:
        registry: The registry to bind every metric to.

    Returns:
        The `Metrics` bundle.
    """
    return Metrics(
        requests_total=Counter(
            "veris_api_requests_total",
            "Total HTTP requests received.",
            ["method", "path", "status_code"],
            registry=registry,
        ),
        request_duration_seconds=Histogram(
            "veris_api_request_duration_seconds",
            "HTTP request latency in seconds.",
            ["method", "path"],
            registry=registry,
        ),
        requests_failed_total=Counter(
            "veris_api_requests_failed_total",
            "Total HTTP requests that ended in a 5xx response.",
            ["method", "path"],
            registry=registry,
        ),
        active_evaluations=Gauge(
            "veris_api_active_evaluations",
            "Evaluations (standalone or pipeline-triggered) currently running.",
            registry=registry,
        ),
    )


def render_metrics(registry: CollectorRegistry) -> tuple[bytes, str]:
    """Render `registry` in the Prometheus text exposition format.

    Args:
        registry: The registry to render.

    Returns:
        A `(body, content_type)` tuple ready to return as an HTTP response.
    """
    return generate_latest(registry), CONTENT_TYPE_LATEST
