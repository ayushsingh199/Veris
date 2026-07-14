"""DI provider for `APISettings`.

Reads from `request.app.state` rather than a module-level cache — each
`FastAPI` app instance (production, or a fresh one per test) gets its own
settings, so there is no shared global a test could leak into another.
"""

from __future__ import annotations

from fastapi import Request

from veris.api.config import APISettings


def get_api_settings(request: Request) -> APISettings:
    """Return the current app instance's `APISettings`.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `APISettings` built when this app was created.
    """
    settings: APISettings = request.app.state.settings
    return settings
