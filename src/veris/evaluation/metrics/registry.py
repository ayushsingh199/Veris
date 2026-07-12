"""Metric registry: maps metric names to `Metric` implementations.

Metrics self-register by calling `register_metric()` at the bottom of
their own module (see `veris.evaluation.metrics.accuracy`). This module
and `EvaluationRunner` never need to change to add a new metric.
"""

from __future__ import annotations

import logging

from veris.evaluation.exceptions import MetricNotRegisteredError
from veris.evaluation.metrics.base import Metric

_LOGGER = logging.getLogger(__name__)

_REGISTRY: dict[str, type[Metric]] = {}


def register_metric(name: str, metric_cls: type[Metric]) -> None:
    """Register a `Metric` implementation under a metric name.

    Args:
        name: The metric name, e.g. 'accuracy'.
        metric_cls: The `Metric` subclass implementing that metric.

    Raises:
        ValueError: If `name` is blank, or `metric_cls` does not subclass `Metric`.
    """
    if not name or not name.strip():
        raise ValueError("metric name must not be blank")
    if not (isinstance(metric_cls, type) and issubclass(metric_cls, Metric)):
        raise ValueError(f"{metric_cls!r} must be a subclass of Metric")
    if name in _REGISTRY and _REGISTRY[name] is not metric_cls:
        _LOGGER.warning("Overwriting metric registration: %s", name)
    _LOGGER.info("Registering metric: %s -> %s", name, metric_cls.__name__)
    _REGISTRY[name] = metric_cls


def get_metric_class(name: str) -> type[Metric]:
    """Look up the `Metric` implementation registered under `name`.

    Args:
        name: The metric name, e.g. 'accuracy'.

    Returns:
        The registered `Metric` subclass.

    Raises:
        MetricNotRegisteredError: If no metric is registered under `name`.
    """
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        _LOGGER.error("Unknown metric requested: %s (known: %s)", name, sorted(_REGISTRY))
        raise MetricNotRegisteredError(
            f"No metric registered as {name!r}. Known metrics: {sorted(_REGISTRY)}"
        ) from exc


def list_metrics() -> list[str]:
    """Return the names of all currently registered metrics.

    Returns:
        A sorted list of registered metric names.
    """
    return sorted(_REGISTRY)
