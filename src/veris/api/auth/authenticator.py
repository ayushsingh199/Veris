"""`Authenticator`: the interface every authentication strategy implements.

Mirrors `SCMProvider`/`NotificationChannel` from earlier phases: a small
port with one job, so swapping `NoOpAuthenticator` for `APIKeyAuthenticator`
(or a future OAuth/JWT authenticator) never touches a single route.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from pydantic import BaseModel, ConfigDict, Field


class AuthResult(BaseModel):
    """The outcome of a successful authentication attempt."""

    model_config = ConfigDict(frozen=True)

    authenticated: bool = Field(..., description="Always true — a failed attempt raises instead.")
    principal: str | None = Field(
        default=None,
        description="An identifier for the caller, safe to log (never the raw secret).",
    )


class Authenticator(ABC):
    """Verifies a single extracted credential and identifies the caller."""

    name: str

    @abstractmethod
    def authenticate(self, credential: str | None) -> AuthResult:
        """Verify a credential extracted from the request.

        Args:
            credential: The raw credential string (API key or bearer
                token), or None if the request carried none.

        Returns:
            The `AuthResult` for a successful attempt.

        Raises:
            AuthenticationError: If the credential is missing or invalid.
        """
