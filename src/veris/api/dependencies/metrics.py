"""DI provider for the app's Prometheus metric bundle."""

from __future__ import annotations

from fastapi import Request

from veris.api.metrics import Metrics


def get_metrics(request: Request) -> Metrics:
    """Return the app's Prometheus metric bundle.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `Metrics` bundle built at app startup.
    """
    metrics: Metrics = request.app.state.metrics
    return metrics
