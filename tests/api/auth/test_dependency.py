"""Tests for the FastAPI wiring in `veris.api.auth.dependency`."""

from __future__ import annotations

import pytest

from veris.api.auth.authenticator import AuthResult
from veris.api.auth.dependency import _extract_credential, require_authentication
from veris.api.auth.exceptions import AuthenticationError
from veris.api.auth.noop import NoOpAuthenticator


def test_extract_credential_prefers_x_api_key() -> None:
    """X-API-Key takes precedence over Authorization when both are present."""
    assert _extract_credential("Bearer bearer-token", "api-key-value") == "api-key-value"


def test_extract_credential_parses_bearer_scheme() -> None:
    """A 'Bearer <token>' Authorization header yields the bare token."""
    assert _extract_credential("Bearer my-token", None) == "my-token"


def test_extract_credential_falls_back_to_raw_authorization() -> None:
    """A non-Bearer Authorization header is passed through as-is."""
    assert _extract_credential("raw-value", None) == "raw-value"


def test_extract_credential_returns_none_when_absent() -> None:
    """No headers at all yields None."""
    assert _extract_credential(None, None) is None


async def test_require_authentication_delegates_to_authenticator() -> None:
    """require_authentication extracts a credential and calls through to the authenticator."""
    result = await require_authentication(
        authorization=None, x_api_key="k", authenticator=NoOpAuthenticator()
    )
    assert result.authenticated is True


async def test_require_authentication_propagates_authentication_error() -> None:
    """A failing authenticator's AuthenticationError propagates unchanged."""

    class _AlwaysFails(NoOpAuthenticator):
        def authenticate(self, credential: str | None) -> AuthResult:
            raise AuthenticationError("nope")

    with pytest.raises(AuthenticationError):
        await require_authentication(
            authorization=None, x_api_key=None, authenticator=_AlwaysFails()
        )
