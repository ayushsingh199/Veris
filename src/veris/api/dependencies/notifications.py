"""DI provider for the `NotificationDispatcher`."""

from __future__ import annotations

from fastapi import Request

from veris.notifications.dispatcher import NotificationDispatcher


def get_notification_dispatcher(request: Request) -> NotificationDispatcher | None:
    """Return the app's configured `NotificationDispatcher`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `NotificationDispatcher` built at app startup.
    """
    dispatcher: NotificationDispatcher | None = request.app.state.notification_dispatcher
    return dispatcher
