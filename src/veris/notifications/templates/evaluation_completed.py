"""`EvaluationCompletedTemplate`: a routine, informational run-completed notification."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.evaluation.results import EvaluationSummary
from veris.notifications.models import NotificationMessage
from veris.notifications.templates.base import NotificationTemplate

_LOGGER = logging.getLogger(__name__)


class EvaluationCompletedTemplate(NotificationTemplate):
    """Summarizes a completed evaluation run, independent of any regression comparison."""

    name = "evaluation_completed"

    def __init__(self, summary: EvaluationSummary, *, report_url: str | None = None) -> None:
        """Initialize the template.

        Args:
            summary: The completed run's summary.
            report_url: A link to the run's HTML report, if one was generated.
        """
        self._summary = summary
        self._report_url = report_url

    def render(self) -> NotificationMessage:
        """Build the notification message.

        Returns:
            The populated `NotificationMessage`, severity always `'PASS'`
            (this template is informational, not an alert).
        """
        summary = self._summary
        success_rate = (
            summary.successful_predictions / summary.total_records if summary.total_records else 0.0
        )
        summary_fields = {
            "Task": summary.task_name,
            "Records": str(summary.total_records),
            "Success Rate": f"{success_rate:.1%}",
            "Duration": f"{summary.duration_seconds:.2f}s",
        }
        for metric in summary.metrics:
            summary_fields[metric.metric_name] = f"{metric.value:.4g}"

        message = NotificationMessage(
            title=f"Evaluation Completed: {summary.task_name}",
            body=(
                f"Evaluation run {summary.run_id} for '{summary.task_name}' completed with "
                f"{success_rate:.1%} success rate ({summary.successful_predictions}/"
                f"{summary.total_records} records)."
            ),
            severity="PASS",
            summary_fields=summary_fields,
            links={"Report": self._report_url} if self._report_url else {},
            metadata={
                "template_name": self.name,
                "run_id": summary.run_id,
                "task_name": summary.task_name,
                "dedup_key": f"evaluation_completed:{summary.run_id}",
            },
            created_at=datetime.now(UTC),
        )
        _LOGGER.debug("Rendered evaluation_completed message: run_id=%s", summary.run_id)
        return message
