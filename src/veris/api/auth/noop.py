"""`NoOpAuthenticator`: allows every request through unauthenticated.

The default when `APISettings.auth_mode` is `'none'` — local development
and the test suite never need real API keys configured.
"""

from __future__ import annotations

import logging

from veris.api.auth.authenticator import Authenticator, AuthResult

_LOGGER = logging.getLogger(__name__)


class NoOpAuthenticator(Authenticator):
    """Accepts every request, regardless of credentials supplied."""

    name = "none"

    def authenticate(self, credential: str | None) -> AuthResult:
        """Always succeed.

        Args:
            credential: Ignored.

        Returns:
            `AuthResult(authenticated=True, principal="anonymous")`.
        """
        _LOGGER.debug("NoOpAuthenticator: allowing request unauthenticated")
        return AuthResult(authenticated=True, principal="anonymous")
