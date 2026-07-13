"""`SystemErrorTemplate`: reports an internal Veris failure (not a model regression)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from veris.notifications.models import NotificationMessage
from veris.notifications.templates.base import NotificationTemplate

_LOGGER = logging.getLogger(__name__)
_REASON_PREVIEW_LENGTH = 80


class SystemErrorTemplate(NotificationTemplate):
    """Summarizes an internal error — a crashed evaluation run, a broken store, etc.

    Distinct from every other template: it reports on Veris' own health,
    not on a model's evaluation results.
    """

    name = "system_error"

    def __init__(self, error: Exception | str, *, context: dict[str, Any] | None = None) -> None:
        """Initialize the template.

        Args:
            error: The exception (or a plain description) to report.
            context: Free-form extra details, e.g. `{'component': 'RegressionEngine'}`.
        """
        self._error = error
        self._context = context or {}

    def render(self) -> NotificationMessage:
        """Build the notification message.

        Returns:
            The populated `NotificationMessage`, severity always `'CRITICAL'`.
        """
        error_type = type(self._error).__name__ if isinstance(self._error, Exception) else "Error"
        reason = str(self._error)
        summary_fields = {str(key): str(value) for key, value in self._context.items()}

        message = NotificationMessage(
            title=f"System Error: {error_type}",
            body=reason,
            severity="CRITICAL",
            summary_fields=summary_fields,
            metadata={
                "template_name": self.name,
                "error_type": error_type,
                "dedup_key": f"system_error:{error_type}:{reason[:_REASON_PREVIEW_LENGTH]}",
            },
            created_at=datetime.now(UTC),
        )
        _LOGGER.debug("Rendered system_error message: error_type=%s", error_type)
        return message
