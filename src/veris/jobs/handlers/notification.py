"""Notification job handler: dispatches one `NotificationMessage` via `NotificationDispatcher`.

Pure composition — `create_default_dispatcher` is the unchanged Phase 9
factory, reused exactly as `veris.pipeline.steps.notification` already
reuses it.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from veris.notifications import NotificationMessage, create_default_dispatcher

_LOGGER = logging.getLogger(__name__)

_DEFAULT_SEVERITY = "WARNING"


async def run_notification_job(payload: dict[str, Any]) -> dict[str, Any]:
    """Dispatch one notification message from a job payload.

    Args:
        payload: Must contain `title` and `body`. May contain `severity`
            (defaults to `'WARNING'`), `summary_fields`, `links`, and
            `metadata`.

    Returns:
        A dict with how many channels were attempted and how many succeeded.

    Raises:
        KeyError: If `title` or `body` is missing from the payload.
    """
    message = NotificationMessage(
        title=payload["title"],
        body=payload["body"],
        severity=payload.get("severity", _DEFAULT_SEVERITY),
        summary_fields=payload.get("summary_fields", {}),
        links=payload.get("links", {}),
        metadata=payload.get("metadata", {}),
        created_at=datetime.now(UTC),
    )
    dispatcher = create_default_dispatcher()
    results = await dispatcher.dispatch(message)
    succeeded = sum(1 for result in results if result.success)
    _LOGGER.info("Notification job completed: succeeded=%d/%d", succeeded, len(results))
    return {"succeeded": succeeded, "total": len(results)}
