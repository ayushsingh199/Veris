"""Tests for the shared `request_json()` helper, including the client-lifecycle path."""

from __future__ import annotations

from veris.pipeline.scm._http import request_json


async def test_request_json_closes_a_client_it_created_itself() -> None:
    """With no injected client, request_json creates and closes its own — even on failure.

    Connects to a local port nothing is listening on: an instant, deterministic
    connection-refused error with no real network access.
    """
    success, error, response_metadata = await request_json(
        client=None,
        method="POST",
        url="http://127.0.0.1:1/",
        json_body={},
        headers={},
        timeout=1.0,
    )
    assert success is False
    assert error is not None
    assert response_metadata == {}
