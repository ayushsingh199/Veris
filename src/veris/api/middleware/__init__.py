"""Custom ASGI middleware (Part G).

CORS and gzip compression use Starlette's own `CORSMiddleware`/
`GZipMiddleware` directly in `create_app()` — no reason to reimplement
well-tested framework middleware for those two concerns. "Unhandled
exception translation" is likewise satisfied by a framework mechanism
rather than a custom middleware class: `veris.api.exceptions.handlers`
registers a handler for the bare `Exception` type, which FastAPI/Starlette
attaches to `ServerErrorMiddleware` — the framework's own outermost
safety net, wrapping every middleware below it (including the three
here). A separate custom "catch anything" middleware would sit *inside*
that net and silently swallow exceptions before `ServerErrorMiddleware`
(and the registered handler) ever saw them — exactly the kind of
duplicated, shadowing logic this project avoids.
"""

from __future__ import annotations

from veris.api.middleware.observability import ObservabilityMiddleware
from veris.api.middleware.request_id import RequestIDMiddleware
from veris.api.middleware.security_headers import SecurityHeadersMiddleware

__all__ = [
    "ObservabilityMiddleware",
    "RequestIDMiddleware",
    "SecurityHeadersMiddleware",
]
