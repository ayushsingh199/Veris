"""Tests for `NoOpAuthenticator` and `APIKeyAuthenticator`, independent of FastAPI."""

from __future__ import annotations

import pytest

from veris.api.auth.api_key import APIKeyAuthenticator
from veris.api.auth.exceptions import AuthenticationError
from veris.api.auth.noop import NoOpAuthenticator


def test_noop_authenticator_accepts_any_credential() -> None:
    """NoOpAuthenticator always succeeds, with or without a credential."""
    authenticator = NoOpAuthenticator()
    assert authenticator.authenticate(None).authenticated is True
    assert authenticator.authenticate("anything").authenticated is True
    assert authenticator.authenticate(None).principal == "anonymous"


def test_api_key_authenticator_rejects_empty_key_set() -> None:
    """APIKeyAuthenticator refuses to be constructed with no valid keys."""
    with pytest.raises(ValueError, match="must not be empty"):
        APIKeyAuthenticator([])


def test_api_key_authenticator_accepts_known_key() -> None:
    """A known API key authenticates successfully."""
    authenticator = APIKeyAuthenticator(["secret-key"])
    result = authenticator.authenticate("secret-key")
    assert result.authenticated is True
    assert result.principal is not None
    assert "secret-key" not in result.principal


def test_api_key_authenticator_rejects_unknown_key() -> None:
    """An unknown API key raises AuthenticationError."""
    authenticator = APIKeyAuthenticator(["secret-key"])
    with pytest.raises(AuthenticationError):
        authenticator.authenticate("wrong-key")


def test_api_key_authenticator_rejects_missing_credential() -> None:
    """A None credential raises AuthenticationError."""
    authenticator = APIKeyAuthenticator(["secret-key"])
    with pytest.raises(AuthenticationError):
        authenticator.authenticate(None)
