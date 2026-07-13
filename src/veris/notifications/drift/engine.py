"""`DriftEngine`: windowed trend and gradual-degradation detection over run history.

Operates entirely on `list[RunMetadata]` — the same lightweight shape
`RunStore.query_runs()` / `list_runs()` already return — and never
recomputes a metric; it only reads `RunMetadata.metric_values`, which
`EvaluationRunner`'s metrics already computed. Mirrors `DiffEngine` from
Phase 6: a pure, synchronous, storage-agnostic computation.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from statistics import mean

from veris.notifications.drift.models import DriftResult, DriftTrend
from veris.regression.models import RunMetadata

_LOGGER = logging.getLogger(__name__)

_LOWER_IS_BETTER_METRICS = {"latency", "cost", "token_usage"}
_DEFAULT_WINDOW = 5


class DriftEngine:
    """Detects rolling/moving-average trends and gradual degradation in run history."""

    def __init__(self, *, degradation_threshold: float = 0.05) -> None:
        """Initialize the engine.

        Args:
            degradation_threshold: The minimum absolute fractional change
                (e.g. `0.05` = 5%) between the recent and previous window
                for a degrading trend to be flagged `is_degrading`.
        """
        self._degradation_threshold = degradation_threshold

    def analyze(
        self,
        history: list[RunMetadata],
        *,
        metric_name: str,
        window: int = _DEFAULT_WINDOW,
        higher_is_better: bool | None = None,
    ) -> DriftResult | None:
        """Analyze one metric's trend across a task's run history.

        Args:
            history: Prior runs for a single task, in any order.
            metric_name: The `RunMetadata.metric_values` key to analyze.
            window: How many recent runs to average over. Shrinks
                automatically if there isn't enough history for two full
                windows of this size.
            higher_is_better: Whether a rising value is an improvement.
                Defaults to a per-metric-name convention (`latency`,
                `cost`, `token_usage` are lower-is-better; everything else
                is higher-is-better).

        Returns:
            A `DriftResult`, or None if fewer than two runs reported
            `metric_name`.
        """
        if not history:
            _LOGGER.debug("No history supplied for metric=%s", metric_name)
            return None

        points = sorted(
            (run.started_at, run.metric_values[metric_name])
            for run in history
            if metric_name in run.metric_values
        )
        if len(points) < 2:
            _LOGGER.debug("Not enough data points for metric=%s: %d", metric_name, len(points))
            return None

        effective_window = max(1, min(window, len(points) // 2))
        recent_average = mean(value for _, value in points[-effective_window:])
        previous_average = mean(
            value for _, value in points[-2 * effective_window : -effective_window]
        )
        percent_change = (
            (recent_average - previous_average) / previous_average
            if previous_average != 0
            else None
        )
        resolved_higher_is_better = (
            higher_is_better
            if higher_is_better is not None
            else metric_name not in _LOWER_IS_BETTER_METRICS
        )
        trend, is_degrading = _classify_trend(
            percent_change, resolved_higher_is_better, self._degradation_threshold
        )

        result = DriftResult(
            metric_name=metric_name,
            task_name=history[0].task_name,
            window_size=effective_window,
            recent_average=recent_average,
            previous_average=previous_average,
            percent_change=percent_change,
            trend=trend,
            is_degrading=is_degrading,
            data_points=len(points),
            evaluated_at=datetime.now(UTC),
        )
        _LOGGER.info(
            "Drift analysis: metric=%s task=%s trend=%s is_degrading=%s",
            metric_name,
            result.task_name,
            trend,
            is_degrading,
        )
        return result

    def analyze_accuracy(
        self, history: list[RunMetadata], *, window: int = _DEFAULT_WINDOW
    ) -> DriftResult | None:
        """Analyze accuracy drift. See `analyze()`.

        Args:
            history: Prior runs for a single task.
            window: How many recent runs to average over.

        Returns:
            A `DriftResult`, or None if there isn't enough data.
        """
        return self.analyze(history, metric_name="accuracy", window=window, higher_is_better=True)

    def analyze_latency(
        self, history: list[RunMetadata], *, window: int = _DEFAULT_WINDOW
    ) -> DriftResult | None:
        """Analyze latency drift. See `analyze()`.

        Args:
            history: Prior runs for a single task.
            window: How many recent runs to average over.

        Returns:
            A `DriftResult`, or None if there isn't enough data.
        """
        return self.analyze(history, metric_name="latency", window=window, higher_is_better=False)

    def analyze_cost(
        self, history: list[RunMetadata], *, window: int = _DEFAULT_WINDOW
    ) -> DriftResult | None:
        """Analyze cost drift. See `analyze()`.

        Args:
            history: Prior runs for a single task.
            window: How many recent runs to average over.

        Returns:
            A `DriftResult`, or None if there isn't enough data.
        """
        return self.analyze(history, metric_name="cost", window=window, higher_is_better=False)


def _classify_trend(
    percent_change: float | None, higher_is_better: bool, degradation_threshold: float
) -> tuple[DriftTrend, bool]:
    """Classify a percent change into a trend direction and a degradation flag.

    Args:
        percent_change: The fractional change between windows, or None.
        higher_is_better: Whether a rising value is an improvement.
        degradation_threshold: The minimum magnitude for `is_degrading`.

    Returns:
        A `(trend, is_degrading)` tuple. `trend` reflects direction as
        soon as the change is non-trivial; `is_degrading` only trips once
        the change also exceeds `degradation_threshold` — direction and
        actionability are tracked separately.
    """
    if percent_change is None or abs(percent_change) < degradation_threshold / 2:
        return "stable", False
    improved = (percent_change > 0) == higher_is_better
    if improved:
        return "improving", False
    return "degrading", abs(percent_change) >= degradation_threshold
