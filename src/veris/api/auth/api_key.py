"""`APIKeyAuthenticator`: verifies a credential against a configured set of API keys."""

from __future__ import annotations

import logging
from collections.abc import Iterable

from veris.api.auth.authenticator import Authenticator, AuthResult
from veris.api.auth.exceptions import AuthenticationError

_LOGGER = logging.getLogger(__name__)


class APIKeyAuthenticator(Authenticator):
    """Accepts requests carrying one of a fixed set of configured API keys."""

    name = "api_key"

    def __init__(self, valid_api_keys: Iterable[str]) -> None:
        """Initialize the authenticator.

        Args:
            valid_api_keys: The set of API keys that authenticate successfully.

        Raises:
            ValueError: If `valid_api_keys` is empty.
        """
        keys = frozenset(valid_api_keys)
        if not keys:
            raise ValueError("valid_api_keys must not be empty")
        self._valid_api_keys = keys

    def authenticate(self, credential: str | None) -> AuthResult:
        """Verify the credential against the configured API keys.

        Args:
            credential: The raw API key extracted from the request.

        Returns:
            The `AuthResult`, with a `principal` derived from the key
            without echoing it back in full.

        Raises:
            AuthenticationError: If `credential` is None or not a known key.
        """
        if credential is None or credential not in self._valid_api_keys:
            _LOGGER.warning("API key authentication failed")
            raise AuthenticationError("Invalid or missing API key")
        principal = f"{credential[:4]}..." if len(credential) > 4 else "api-key"
        return AuthResult(authenticated=True, principal=principal)
