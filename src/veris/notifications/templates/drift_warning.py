"""`SlowDriftWarningTemplate`: summarizes a gradual, sustained degradation trend."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.notifications.drift.models import DriftResult
from veris.notifications.models import NotificationMessage
from veris.notifications.templates.base import NotificationTemplate

_LOGGER = logging.getLogger(__name__)


class SlowDriftWarningTemplate(NotificationTemplate):
    """Summarizes a `DriftEngine` trend analysis, framed as a slow-burn warning."""

    name = "slow_drift_warning"

    def __init__(self, drift: DriftResult, *, report_url: str | None = None) -> None:
        """Initialize the template.

        Args:
            drift: The trend analysis to summarize.
            report_url: A link to a relevant dashboard/report, if any.
        """
        self._drift = drift
        self._report_url = report_url

    def render(self) -> NotificationMessage:
        """Build the notification message.

        Returns:
            The populated `NotificationMessage`, severity `'WARNING'` —
            slow drift is a gradual signal, distinct from a `'CRITICAL'`
            single-run regression.
        """
        drift = self._drift
        change = drift.percent_change if drift.percent_change is not None else 0.0
        summary_fields = {
            "Task": drift.task_name,
            "Metric": drift.metric_name,
            "Trend": drift.trend,
            "Recent Average": f"{drift.recent_average:.4g}",
            "Previous Average": f"{drift.previous_average:.4g}",
            "Change": f"{change:+.1%}",
            "Window Size": str(drift.window_size),
            "Data Points": str(drift.data_points),
        }
        message = NotificationMessage(
            title=f"Slow Drift Warning: {drift.metric_name} ({drift.task_name})",
            body=(
                f"{drift.metric_name} has been {drift.trend} by {change:+.1%} over the last "
                f"{drift.window_size} runs, compared to the previous {drift.window_size}."
            ),
            severity="WARNING",
            summary_fields=summary_fields,
            links={"Dashboard": self._report_url} if self._report_url else {},
            metadata={
                "template_name": self.name,
                "task_name": drift.task_name,
                "dedup_key": f"drift:{drift.task_name}:{drift.metric_name}",
            },
            created_at=datetime.now(UTC),
        )
        _LOGGER.debug(
            "Rendered slow_drift_warning message: task=%s metric=%s",
            drift.task_name,
            drift.metric_name,
        )
        return message
