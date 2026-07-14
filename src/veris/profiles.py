"""Runtime configuration profiles: strongly-typed defaults per deployment environment.

`Settings.environment` (`veris.config`) names *which* profile is active;
this module is the single place that says what each profile *means* for
subsystems that want a sensible, environment-aware default (e.g. Part E's
cache backend selection). Nothing here is auto-applied to `Settings`
itself — every `Settings` field keeps its own explicit, environment-var
overridable default, exactly as before this phase. A profile default is
only consulted by a subsystem that explicitly asks for it via
`get_profile_defaults()`, and remains fully overridable by that
subsystem's own environment variables.
"""

from __future__ import annotations

import logging
from typing import Literal

from pydantic import BaseModel, ConfigDict

_LOGGER = logging.getLogger(__name__)

ProfileName = Literal["development", "testing", "staging", "production", "demo"]
"""Every runtime profile Veris recognizes."""


class ProfileDefaults(BaseModel):
    """The advisory defaults one profile suggests to environment-aware subsystems."""

    model_config = ConfigDict(frozen=True)

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    log_format: Literal["json", "console"]
    cache_backend: Literal["memory", "redis"]
    debug: bool


_PROFILE_DEFAULTS: dict[ProfileName, ProfileDefaults] = {
    "development": ProfileDefaults(
        log_level="DEBUG", log_format="console", cache_backend="memory", debug=True
    ),
    "testing": ProfileDefaults(
        log_level="WARNING", log_format="console", cache_backend="memory", debug=True
    ),
    "staging": ProfileDefaults(
        log_level="INFO", log_format="json", cache_backend="redis", debug=False
    ),
    "production": ProfileDefaults(
        log_level="INFO", log_format="json", cache_backend="redis", debug=False
    ),
    "demo": ProfileDefaults(
        log_level="INFO", log_format="console", cache_backend="memory", debug=False
    ),
}


def get_profile_defaults(profile: ProfileName) -> ProfileDefaults:
    """Look up the advisory defaults for one profile.

    Args:
        profile: The active profile name.

    Returns:
        That profile's `ProfileDefaults`.

    Raises:
        KeyError: If `profile` is not a recognized profile name (cannot
            happen for a value that already passed `Settings.environment`
            validation, since both share the same `ProfileName` literal).
    """
    try:
        return _PROFILE_DEFAULTS[profile]
    except KeyError:
        _LOGGER.exception("Unknown profile requested: %s", profile)
        raise


def list_profiles() -> list[ProfileName]:
    """List every recognized profile name.

    Returns:
        All profile names, in the fixed order they're declared above.
    """
    return list(_PROFILE_DEFAULTS.keys())
