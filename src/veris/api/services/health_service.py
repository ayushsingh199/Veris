"""`HealthService`: liveness/readiness checks.

No internal Veris domain model represents "health" — it's purely an API
concern — so this service returns a small local result type rather than a
schema (services never import from `veris.api.schemas`; only routers map
into the API contract).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from veris.storage.run_store import RunStore

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReadinessResult:
    """The outcome of checking one dependency for readiness."""

    name: str
    healthy: bool
    detail: str | None


class HealthService:
    """Reports process liveness and dependency readiness."""

    def __init__(self, run_store: RunStore | None = None) -> None:
        """Initialize the service.

        Args:
            run_store: The persistence backend to check for readiness.
                If None, persistence is treated as intentionally disabled
                (not a readiness failure).
        """
        self._run_store = run_store

    def check_liveness(self) -> bool:
        """Report whether the process itself is alive.

        Returns:
            Always True — if this call executes at all, the process is up.
        """
        return True

    def check_readiness(self) -> list[ReadinessResult]:
        """Check every configured dependency.

        Returns:
            One `ReadinessResult` per dependency checked.
        """
        if self._run_store is None:
            return [ReadinessResult(name="run_store", healthy=True, detail="persistence disabled")]
        try:
            self._run_store.list_runs()
        except Exception as exc:  # a failed readiness check must never raise, only report unhealthy
            _LOGGER.warning("Readiness check failed: run_store error=%s", exc)
            return [ReadinessResult(name="run_store", healthy=False, detail=str(exc))]
        return [ReadinessResult(name="run_store", healthy=True, detail=None)]
