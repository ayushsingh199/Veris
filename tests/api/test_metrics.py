"""Tests for `veris.api.metrics`: metric bundle construction and rendering."""

from __future__ import annotations

from prometheus_client import CollectorRegistry

from veris.api.metrics import create_metrics, render_metrics


def test_create_metrics_binds_to_the_given_registry() -> None:
    """Every metric in the bundle is registered against the passed-in registry."""
    registry = CollectorRegistry()
    metrics = create_metrics(registry)

    metrics.requests_total.labels(method="GET", path="/x", status_code="200").inc()
    metrics.active_evaluations.inc()

    body, _content_type = render_metrics(registry)
    text = body.decode("utf-8")
    assert "veris_api_requests_total" in text
    assert "veris_api_active_evaluations" in text


def test_two_registries_do_not_collide() -> None:
    """A second CollectorRegistry can register the same metric names without raising."""
    create_metrics(CollectorRegistry())
    create_metrics(CollectorRegistry())  # must not raise 'Duplicated timeseries'


def test_render_metrics_returns_prometheus_content_type() -> None:
    """render_metrics reports the standard Prometheus exposition content type."""
    registry = CollectorRegistry()
    create_metrics(registry)
    _body, content_type = render_metrics(registry)
    assert "text/plain" in content_type
