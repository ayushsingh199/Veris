"""DI providers for the persistence backend.

`RunStore` and `ComparisonRepository` are the same `SQLiteRunStore`
instance in practice (it implements both ports), but are exposed as two
separate dependencies so a future split-backend deployment could satisfy
them independently.
"""

from __future__ import annotations

from fastapi import Request

from veris.regression.repository import ComparisonRepository
from veris.storage.run_store import RunStore


def get_run_store(request: Request) -> RunStore | None:
    """Return the app's configured `RunStore`, if persistence is enabled.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `RunStore`, or None if no persistent backend is configured.
    """
    run_store: RunStore | None = request.app.state.run_store
    return run_store


def get_comparison_repository(request: Request) -> ComparisonRepository | None:
    """Return the app's configured `ComparisonRepository`, if persistence is enabled.

    Args:
        request: The current request, used only to reach `app.state`.

    Returns:
        The `ComparisonRepository`, or None if no persistent backend is configured.
    """
    comparison_repository: ComparisonRepository | None = request.app.state.run_store
    return comparison_repository
