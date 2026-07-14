"""Typed exceptions for the authentication layer."""

from __future__ import annotations


class AuthenticationError(Exception):
    """Raised when a request's credentials are missing or invalid.

    Framework-agnostic on purpose: `Authenticator` implementations raise
    this plain exception; only `veris.api.exceptions.handlers` (the one
    place allowed to know about HTTP) translates it into a 401 response.
    """
