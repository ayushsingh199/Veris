"""Notification test endpoint. Dispatch runs as a background task (Part J) —
sending a Slack/webhook message is real network I/O the caller shouldn't
have to wait on.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, BackgroundTasks, Depends, status

from veris.api.auth import require_authentication
from veris.api.dependencies.services import get_notification_service
from veris.api.exceptions.api_exceptions import ServiceUnavailableAPIError
from veris.api.schemas.notifications import NotificationTestRequest, NotificationTestResponse
from veris.api.services.notification_service import NotificationService

_LOGGER = logging.getLogger(__name__)

router = APIRouter(
    prefix="/notifications", tags=["notifications"], dependencies=[Depends(require_authentication)]
)


@router.post(
    "/test",
    response_model=NotificationTestResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Dispatch a test notification",
)
async def test_notification(
    payload: NotificationTestRequest,
    background_tasks: BackgroundTasks,
    service: NotificationService = Depends(get_notification_service),
) -> NotificationTestResponse:
    """Build a test notification and queue it for delivery.

    Args:
        payload: The message to send.
        background_tasks: Used to dispatch the message after responding.
        service: Injected `NotificationService`.

    Returns:
        The `NotificationTestResponse` acknowledging the message was queued.

    Raises:
        ServiceUnavailableAPIError: If no notification channels are configured.
    """
    if not service.is_configured:
        raise ServiceUnavailableAPIError("No notification channels are configured.")
    message = service.build_test_message(
        title=payload.title, body=payload.body, severity=payload.severity
    )
    background_tasks.add_task(service.dispatch, message)
    return NotificationTestResponse(
        queued=True, dedup_key=message.dedup_key, severity=message.severity
    )
