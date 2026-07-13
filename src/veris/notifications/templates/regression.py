"""`RegressionTemplate`: covers both "Regression Detected" and "Critical Regression".

One class, not two: the underlying data shape (a `RegressionResult`) is
identical for both scenarios from Part E — only the title's tone and the
message's severity change, and both already come straight from
`RegressionSummary.overall_severity`. A second class would duplicate this
one's logic for a purely cosmetic difference.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from veris.notifications.models import NotificationMessage
from veris.notifications.templates.base import NotificationTemplate
from veris.regression.reports import RegressionResult

_LOGGER = logging.getLogger(__name__)


class RegressionTemplate(NotificationTemplate):
    """Summarizes a baseline-vs-candidate comparison, tone driven by its own severity."""

    name = "regression"

    def __init__(self, regression: RegressionResult, *, report_url: str | None = None) -> None:
        """Initialize the template.

        Args:
            regression: The comparison result to summarize.
            report_url: A link to the comparison's HTML report, if one was generated.
        """
        self._regression = regression
        self._report_url = report_url

    def render(self) -> NotificationMessage:
        """Build the notification message.

        Returns:
            The populated `NotificationMessage`; severity matches
            `RegressionSummary.overall_severity` exactly.
        """
        comparison = self._regression.comparison
        summary = self._regression.summary
        is_critical = summary.overall_severity == "CRITICAL"
        title_prefix = "CRITICAL REGRESSION" if is_critical else "Regression"

        summary_fields = {
            "Task": comparison.task_name,
            "Baseline": comparison.baseline_run_id,
            "Candidate": comparison.candidate_run_id,
            "Regression Score": f"{comparison.overall_regression_score:.1%}",
            "New Failures": str(len(comparison.new_failures)),
            "Resolved Failures": str(len(comparison.resolved_failures)),
            "Rules Failed": f"{summary.rules_failed}/{summary.rules_passed + summary.rules_failed}",
        }

        message = NotificationMessage(
            title=f"{title_prefix} Detected: {comparison.task_name}",
            body=(
                f"Candidate run {comparison.candidate_run_id} compared against baseline "
                f"{comparison.baseline_run_id}: overall severity {summary.overall_severity}, "
                f"{len(comparison.new_failures)} new failure(s)."
            ),
            severity=summary.overall_severity,
            summary_fields=summary_fields,
            links={"Report": self._report_url} if self._report_url else {},
            metadata={
                "template_name": self.name,
                "task_name": comparison.task_name,
                "run_id": comparison.candidate_run_id,
                "dedup_key": f"regression:{comparison.task_name}:{comparison.candidate_run_id}",
            },
            created_at=datetime.now(UTC),
        )
        _LOGGER.debug(
            "Rendered regression message: candidate=%s severity=%s",
            comparison.candidate_run_id,
            summary.overall_severity,
        )
        return message
