"""FastAPI service layer and REST API for Veris (Phase 11).

FastAPI exists *only* inside this package — `create_app()` is the single
factory that wires routers, dependency-injected services, middleware, and
exception handlers together. Business logic stays entirely inside the
existing Veris modules (`evaluation`, `regression`, `reporting`,
`notifications`, `pipeline`, `storage`); `veris.api.services` only
composes them. See `docs/architecture/api-platform.md` for diagrams.
"""

from __future__ import annotations

from veris.api.app import create_app
from veris.api.config import APISettings

__all__ = ["APISettings", "create_app"]
