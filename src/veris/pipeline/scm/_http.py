"""Shared HTTP request helper for `GitHubProvider`.

A small, fresh helper rather than reusing
`veris.notifications.channels._http.post_json` — that module is
underscore-prefixed ("private" to its own package) and supports POST only;
GitHub's REST API also needs `PATCH`. Importing a private module across
packages is worse than the few duplicated lines this avoids.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

_LOGGER = logging.getLogger(__name__)


async def request_json(
    *,
    client: httpx.AsyncClient | None,
    method: str,
    url: str,
    json_body: dict[str, Any],
    headers: dict[str, str],
    timeout: float,
) -> tuple[bool, str | None, dict[str, Any]]:
    """Send a JSON HTTP request, isolating any failure.

    Args:
        client: An injected client to reuse (e.g. for tests), or None to
            create and close a short-lived one for this call.
        method: The HTTP method, e.g. `'POST'`.
        url: The destination URL.
        json_body: The JSON-serializable request body.
        headers: Extra HTTP headers to send.
        timeout: Request timeout, in seconds.

    Returns:
        A `(success, error, response_metadata)` tuple. `response_metadata`
        includes `status_code` when a response was received at all.
    """
    owns_client = client is None
    active_client = client or httpx.AsyncClient(timeout=timeout)
    try:
        response = await active_client.request(method, url, json=json_body, headers=headers)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        _LOGGER.warning(
            "GitHub API request returned an error status: url=%s status=%s",
            url,
            exc.response.status_code,
        )
        return False, str(exc), {"status_code": exc.response.status_code}
    except httpx.HTTPError as exc:
        _LOGGER.warning("GitHub API request failed: url=%s error=%s", url, exc)
        return False, str(exc), {}
    finally:
        if owns_client:
            await active_client.aclose()
    return True, None, {"status_code": response.status_code}
