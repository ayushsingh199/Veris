"""`NotificationChannel`: the port every notification provider implements.

Mirrors `LLMClient` from Phase 4 — one abstract async `send()` method, a
registered `name`, and every concrete implementation isolates its own
failures into a `NotificationResult` rather than raising, so one broken
channel never prevents others from receiving a message.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from veris.notifications.models import NotificationMessage, NotificationResult


class NotificationChannel(ABC):
    """Storage-agnostic interface for delivering a `NotificationMessage`."""

    name: str

    @abstractmethod
    async def send(self, message: NotificationMessage) -> NotificationResult:
        """Deliver a notification message.

        Args:
            message: The message to send.

        Returns:
            A `NotificationResult` describing the outcome. Implementations
            must never raise for delivery failures (network errors, HTTP
            error responses, ...) — those are reported via
            `NotificationResult(success=False, error=...)` instead.
        """
