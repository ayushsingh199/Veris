"""Authentication abstraction: `Authenticator` port + `NoOpAuthenticator`/`APIKeyAuthenticator`.

Configuration-driven (Part F): `APISettings.auth_mode` picks which
implementation `create_app()` builds and attaches to `app.state` — routes
never hardcode a key or choose a strategy themselves.
"""

from __future__ import annotations

from veris.api.auth.api_key import APIKeyAuthenticator
from veris.api.auth.authenticator import Authenticator, AuthResult
from veris.api.auth.dependency import get_authenticator, require_authentication
from veris.api.auth.exceptions import AuthenticationError
from veris.api.auth.noop import NoOpAuthenticator

__all__ = [
    "APIKeyAuthenticator",
    "AuthResult",
    "AuthenticationError",
    "Authenticator",
    "NoOpAuthenticator",
    "get_authenticator",
    "require_authentication",
]
