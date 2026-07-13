"""Shared HTTP POST helper for `SlackChannel` and `WebhookChannel`.

Both channels POST a JSON payload and translate any failure into a
`(success, error, response_metadata)` tuple rather than raising — kept
here once so neither channel duplicates client lifecycle or error
handling.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

_LOGGER = logging.getLogger(__name__)


async def post_json(
    *,
    client: httpx.AsyncClient | None,
    url: str,
    payload: dict[str, Any],
    headers: dict[str, str],
    timeout: float,
) -> tuple[bool, str | None, dict[str, Any]]:
    """POST a JSON payload, isolating any failure.

    Args:
        client: An injected client to reuse (e.g. for tests), or None to
            create and close a short-lived one for this call.
        url: The destination URL.
        payload: The JSON-serializable request body.
        headers: Extra HTTP headers to send.
        timeout: Request timeout, in seconds.

    Returns:
        A `(success, error, response_metadata)` tuple. `response_metadata`
        includes `status_code` when a response was received at all.
    """
    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=timeout)
    try:
        response = await active_client.post(url, json=payload, headers=headers)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        _LOGGER.warning(
            "Notification POST returned an error status: url=%s status=%s",
            url,
            exc.response.status_code,
        )
        return False, str(exc), {"status_code": exc.response.status_code}
    except httpx.HTTPError as exc:
        _LOGGER.warning("Notification POST failed: url=%s error=%s", url, exc)
        return False, str(exc), {}
    finally:
        if owns_client:
            await active_client.aclose()
    return True, None, {"status_code": response.status_code}
