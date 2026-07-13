"""`DailySummaryTemplate`: the periodic digest, replacing one notification per regression."""

from __future__ import annotations

import logging

from veris.notifications.digest import NotificationDigest
from veris.notifications.models import NotificationMessage
from veris.notifications.templates.base import NotificationTemplate

_LOGGER = logging.getLogger(__name__)


class DailySummaryTemplate(NotificationTemplate):
    """Renders a `NotificationDigest` (see Part G / `digest.build_digest()`) as one message."""

    name = "daily_summary"

    def __init__(self, digest: NotificationDigest) -> None:
        """Initialize the template.

        Args:
            digest: The pre-built digest to render.
        """
        self._digest = digest

    def render(self) -> NotificationMessage:
        """Build the notification message.

        Returns:
            The populated `NotificationMessage`; severity matches
            `NotificationDigest.overall_severity`.
        """
        digest = self._digest
        summary_fields = {
            "Task": digest.task_name,
            "Runs Evaluated": str(digest.runs_evaluated),
            "Regressions": str(digest.regressions_detected),
            "Improvements": str(digest.improvements_detected),
            "Overall Severity": digest.overall_severity,
            "Top Failing Metrics": (
                ", ".join(digest.top_failing_metrics) if digest.top_failing_metrics else "none"
            ),
        }
        message = NotificationMessage(
            title=f"Daily Summary: {digest.task_name}",
            body=(
                f"{digest.runs_evaluated} run(s) evaluated: {digest.regressions_detected} "
                f"regression(s), {digest.improvements_detected} improvement(s). {digest.trend_summary}"
            ),
            severity=digest.overall_severity,
            summary_fields=summary_fields,
            links=digest.report_links,
            metadata={
                "template_name": self.name,
                "task_name": digest.task_name,
                "dedup_key": f"daily_summary:{digest.task_name}:{digest.generated_at.date().isoformat()}",
            },
            created_at=digest.generated_at,
        )
        _LOGGER.debug("Rendered daily_summary message: task=%s", digest.task_name)
        return message
