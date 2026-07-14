"""FastAPI wiring for authentication: header extraction + the `Authenticator` port.

This is the one file in `veris.api.auth` allowed to know FastAPI exists —
`Authenticator`/`AuthResult`/`AuthenticationError` themselves are plain
Python, reusable outside a web framework entirely.
"""

from __future__ import annotations

from fastapi import Depends, Header, Request

from veris.api.auth.authenticator import Authenticator, AuthResult


def get_authenticator(request: Request) -> Authenticator:
    """Return this app instance's configured `Authenticator`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `Authenticator` built once at app startup from `APISettings`.
    """
    authenticator: Authenticator = request.app.state.authenticator
    return authenticator


def _extract_credential(authorization: str | None, x_api_key: str | None) -> str | None:
    """Extract a single credential from the supported header forms (Part F).

    Args:
        authorization: The raw `Authorization` header value, if present.
        x_api_key: The raw `X-API-Key` header value, if present.

    Returns:
        `X-API-Key` takes precedence when both are set; `Authorization`
        supports a `Bearer <token>` scheme or a bare value. None if
        neither header was supplied.
    """
    if x_api_key:
        return x_api_key
    if authorization:
        scheme, separator, token = authorization.partition(" ")
        if separator and scheme.lower() == "bearer":
            return token
        return authorization
    return None


async def require_authentication(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authenticator: Authenticator = Depends(get_authenticator),
) -> AuthResult:
    """Authenticate the current request, for use as a router dependency.

    Args:
        authorization: The `Authorization` header, if present.
        x_api_key: The `X-API-Key` header, if present.
        authenticator: The app's configured `Authenticator`.

    Returns:
        The `AuthResult` for a successful attempt.

    Raises:
        AuthenticationError: If no valid credential was supplied.
    """
    credential = _extract_credential(authorization, x_api_key)
    return authenticator.authenticate(credential)
