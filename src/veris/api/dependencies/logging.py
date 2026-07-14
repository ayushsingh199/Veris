"""DI provider for a request-scoped logger.

Every log line emitted through this adapter automatically carries the
request's correlation id, without every router having to thread it
through manually.
"""

from __future__ import annotations

import logging

from fastapi import Request

_BASE_LOGGER = logging.getLogger("veris.api.request")


def get_request_logger(request: Request) -> logging.LoggerAdapter[logging.Logger]:
    """Build a logger adapter bound to the current request's id.

    Args:
        request: The current request, used to read `request.state.request_id`.

    Returns:
        A `LoggerAdapter` that injects `request_id` into every log record.
    """
    request_id = getattr(request.state, "request_id", None)
    return logging.LoggerAdapter(_BASE_LOGGER, {"request_id": request_id})
