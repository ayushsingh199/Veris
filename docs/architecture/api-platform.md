# FastAPI Service Layer and REST API

`veris.api` exposes the whole Veris platform through a versioned REST
API. FastAPI exists *only* inside this package — every router calls
exactly one application service, and every service only composes
existing engines from earlier phases. Nothing here duplicates business
logic; it only orchestrates and translates to/from HTTP.

## API architecture

```mermaid
flowchart TB
    CLIENT["HTTP client"] --> APP["create_app()<br/>(the only place FastAPI is wired up)"]

    subgraph APP_LAYERS["veris.api"]
        MW["middleware/<br/>RequestID, Observability, SecurityHeaders"]
        ROUTERS["routers/v1/<br/>typed request/response models only"]
        SERVICES["services/<br/>compose existing engines"]
        SCHEMAS["schemas/<br/>dedicated API contract models"]
        AUTH["auth/<br/>Authenticator port"]
        DEPS["dependencies/<br/>DI providers, read app.state"]
        EXC["exceptions/<br/>APIError hierarchy + handlers"]
    end

    subgraph ENGINES["Existing Veris engines (Phases 5-10) — unchanged"]
        RUNNER["EvaluationRunner"]
        REGRESSION["RegressionEngine /<br/>ComparisonRepository"]
        REPORT["ReportBuilder"]
        NOTIFY["NotificationDispatcher"]
        PIPELINE["EvaluationPipeline"]
        STORE["RunStore"]
    end

    CLIENT --> MW --> ROUTERS
    ROUTERS --> SCHEMAS
    ROUTERS --> DEPS
    DEPS --> AUTH
    DEPS --> SERVICES
    ROUTERS --> EXC
    SERVICES --> RUNNER
    SERVICES --> REGRESSION
    SERVICES --> REPORT
    SERVICES --> NOTIFY
    SERVICES --> PIPELINE
    SERVICES --> STORE

    classDef port fill:#fff4e5,stroke:#c98a1f
    class AUTH,SERVICES port
```

**Why nothing here duplicates business logic:** every arrow from
`services/` points at a class that already existed before Phase 11 —
`RunService` wraps `RunStore`, `EvaluationService` wraps
`EvaluationRunner`, `PipelineService` is a one-line forward to
`EvaluationPipeline`. Deleting `veris.api` entirely would leave every
earlier phase fully functional, exactly like deleting `veris.pipeline`
(Phase 10) or `veris.notifications` (Phase 9) before it.

## HTTP request lifecycle

```mermaid
sequenceDiagram
    participant Client
    participant MW as Middleware chain
    participant Router
    participant Auth as require_authentication
    participant Service
    participant Engine as Existing Veris engine

    Client->>MW: HTTP request
    MW->>MW: RequestIDMiddleware: attach/generate X-Request-ID
    MW->>Router: (SecurityHeaders, CORS, GZip pass through)
    Router->>Auth: Depends(require_authentication)
    alt invalid or missing credential
        Auth-->>Client: 401 ErrorResponse (via registered handler)
    else authenticated
        Router->>Service: call exactly one service method
        Service->>Engine: compose existing engine(s)
        Engine-->>Service: domain model (RunMetadata, EvaluationResult, ...)
        Service-->>Router: domain model / service-local result type
        Router->>Router: map to schemas.* response model
        Router-->>MW: JSON response
        MW->>MW: ObservabilityMiddleware: log + time + record metrics
        MW-->>Client: response (X-Request-ID, X-Process-Time, security headers)
    end
```

**Why the router does the domain→schema mapping, not the service:**
services speak only in domain models (or small result types with no API
awareness) so they stay usable outside HTTP entirely; routers own the
API contract, so a small `_to_response()` helper colocated with each
router is the one place a domain model's shape is translated into what
Part D calls a "dedicated API schema" — never the internal model itself.

## Dependency injection

```mermaid
flowchart LR
    subgraph STARTUP["create_app() — once per app instance"]
        SETTINGS["APISettings"] --> STATE["app.state"]
        RUNSTORE["create_default_run_store()"] --> STATE
        DISPATCHER["create_default_dispatcher()"] --> STATE
        PIPELINE["create_default_evaluation_pipeline()"] --> STATE
        AUTHENTICATOR["APIKeyAuthenticator / NoOpAuthenticator"] --> STATE
        METRICS["create_metrics(CollectorRegistry())"] --> STATE
    end

    subgraph REQUEST["Per request"]
        PROVIDER["dependencies.get_run_store(request)<br/>reads request.app.state.run_store"]
        SVC["dependencies.get_run_service(...)<br/>constructs a fresh RunService(run_store)"]
    end

    STATE -.->|"request.app.state"| PROVIDER
    PROVIDER --> SVC
    SVC --> ROUTE["router function"]

    TEST["Test: app.dependency_overrides[get_run_service] = lambda: fake"] -.->|"replaces"| SVC

    classDef port fill:#fff4e5,stroke:#c98a1f
    class PROVIDER,SVC port
```

**Why this satisfies "avoid global singletons" (Part E):** every
expensive, stateful resource (`RunStore`'s connection pool,
`NotificationDispatcher`, `EvaluationPipeline`, `ReportBuilder`) is built
once, but scoped to one specific `app` instance's `state` — not a
module-level Python variable every import shares. A second
`create_app()` call (every test does this) gets fully independent
resources, and any single provider is replaceable per-test via
`app.dependency_overrides` without touching any other wiring.

## Middleware pipeline

```mermaid
flowchart TB
    REQ["Incoming request"] --> SEM["ServerErrorMiddleware<br/>(Starlette's own outermost safety net —<br/>hosts the registered Exception handler)"]
    SEM --> OBS["ObservabilityMiddleware<br/>(added last -> outermost of the three below)"]
    OBS --> SEC["SecurityHeadersMiddleware"]
    SEC --> RID["RequestIDMiddleware"]
    RID --> CORS["CORSMiddleware (Starlette)"]
    CORS --> GZIP["GZipMiddleware (Starlette)"]
    GZIP --> EM["ExceptionMiddleware<br/>(Starlette's own — HTTPException,<br/>RequestValidationError, registered domain exceptions)"]
    EM --> ROUTE["Router -> Service -> Engine"]

    ROUTE -.->|"unregistered Exception propagates"| EM
    EM -.->|"propagates further:<br/>not HTTPException/RequestValidationError"| GZIP
    GZIP -.-> CORS -.-> RID -.-> SEC -.-> OBS
    OBS -.->|"records failure metric, re-raises"| SEM
    SEM -.->|"calls the registered Exception handler"| RESP["ErrorResponse(error_code='internal_error')"]

    classDef starlette fill:#e8f0fe,stroke:#4a6fa5
    class SEM,CORS,GZIP,EM starlette
```

**Why there is no custom "catch-all exception" middleware:** Starlette's
`add_middleware()` inserts each call at the *front* of its internal list,
which — after the framework's own wrapping order is worked through —
places the *last*-added user middleware closest to `ServerErrorMiddleware`
and the *first*-added closest to the router. A bare `Exception`/500
handler registered via `add_exception_handler` is attached to
`ServerErrorMiddleware` specifically (Starlette special-cases it), not to
`ExceptionMiddleware`. A custom middleware that swallows every exception
would sit *inside* `ServerErrorMiddleware` and silently intercept
failures before that registered handler ever ran — exactly the kind of
shadowing bug this design avoids by using the framework's own mechanism
instead of a hand-rolled duplicate.

## PR-to-production request example

```mermaid
sequenceDiagram
    participant Caller
    participant API as POST /api/v1/evaluations
    participant BG as BackgroundTasks
    participant Store as RunStore
    participant Report as ReportService

    Caller->>API: POST {task_name, model, metrics}
    API->>API: EvaluationService.run_evaluation() (awaited, synchronous)
    API-->>Caller: 201 EvaluationResponse (run_id, metrics, ...)
    API->>BG: schedule persist(result)
    API->>BG: schedule report_service.generate_and_cache(run_id)
    BG->>Store: save_run(result)
    BG->>Report: build + cache HTML report

    Caller->>API: GET /api/v1/runs/{run_id}
    API-->>Caller: 200 RunDetail (now persisted)
    Caller->>API: GET /api/v1/reports/{run_id}/download
    API-->>Caller: 200 text/html (served from cache)
```

**Why evaluation itself is synchronous but persistence/reporting are
background tasks:** the caller needs the generated `run_id` back in the
response, and `EvaluationRunner` generates it internally with no way to
hand it out ahead of time — so the evaluation itself must be awaited.
Once the result exists, persisting it and pre-rendering its report are
pure I/O with no bearing on what the caller already received, so they
run after the response is sent (Part J), keeping request latency low.
