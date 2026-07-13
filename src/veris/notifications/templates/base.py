"""`NotificationTemplate`: the interface every notification template implements.

Each concrete template is constructed with whatever typed domain data it
needs (an `EvaluationSummary`, a `RegressionResult`, a `DriftResult`, ...)
and exposes a single zero-argument `render()` — mirroring `BaselineStrategy`
and `RegressionRule` from Phase 6: construct with context, then produce
output. Templates never format for a specific channel; that's
`NotificationChannel`'s job.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.notifications.models import NotificationMessage


class NotificationTemplate(ABC):
    """Builds a channel-agnostic `NotificationMessage` from typed domain data."""

    name: str

    @abstractmethod
    def render(self) -> NotificationMessage:
        """Build the notification message.

        Returns:
            The populated `NotificationMessage`.
        """
