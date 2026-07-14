# Production Deployment and Operations Platform

Phase 12 turns Veris into a deployable system without changing any engine
from Phases 1-11: a Docker Compose topology, a backend-agnostic
background job system, a `Cache` abstraction, expanded observability,
release metadata, and a polished CLI. Every piece here composes what
already existed — deleting `veris.jobs`, `veris.cache`,
`veris.observability`, `veris.release`, or `veris.cli` entirely would
leave every earlier phase, including the REST API, fully functional.

## Deployment topology

```mermaid
flowchart TB
    CLIENT["Client"] --> NGINX["nginx<br/>reverse proxy, port 80"]
    NGINX --> APP["app<br/>veris serve (FastAPI + uvicorn), port 8000"]

    subgraph SHARED["Shared state"]
        DATA[("veris-data volume<br/>SQLite database")]
        REPORTS[("veris-reports volume<br/>generated HTML reports")]
        REDIS[("redis<br/>shared Cache backend")]
    end

    APP --> DATA
    APP --> REPORTS
    APP --> REDIS
    WORKER["worker<br/>veris worker (Worker + JobQueue)"] --> DATA
    WORKER --> REPORTS
    WORKER --> REDIS

    PROM["prometheus<br/>scrapes app:8000/metrics"] --> APP
    GRAFANA["grafana<br/>dashboards, port 3000"] --> PROM

    APP -.->|"depends_on: service_healthy"| REDIS
    WORKER -.->|"depends_on: service_healthy"| APP
    WORKER -.->|"depends_on: service_healthy"| REDIS
    NGINX -.->|"depends_on: service_healthy"| APP

    classDef data fill:#e8f0fe,stroke:#4a6fa5
    class DATA,REPORTS,REDIS data
```

**Why `app` and `worker` share volumes instead of a network API between
them:** both are the same Docker image running different commands
(`veris serve` vs `veris worker`) against the same `SQLAlchemy` database
URL and report output directory — exactly how a single-machine deployment
of any `RunStore`-backed system would share a SQLite file today, and
already the pattern `StorageSettings.database_url` was designed around
(swap the URL for PostgreSQL and both processes point at a real server
instead, no code change). `depends_on: condition: service_healthy` (not
just container-start ordering) means `worker` and `nginx` never receive
traffic/jobs before `app` can actually serve a request.

## Background job system

```mermaid
flowchart LR
    ENQUEUE["Caller: queue.enqueue(job_type, payload)"] --> QUEUE["JobQueue<br/>(InMemoryJobQueue today)"]
    QUEUE --> WORKER["Worker.run_forever()"]
    WORKER -->|"dequeue()"| QUEUE
    WORKER -->|"mark_running / mark_succeeded / mark_failed"| QUEUE
    WORKER --> RUNNER["JobRunner<br/>job_type -> handler registry"]
    RUNNER --> EVAL["run_evaluation_job<br/>-> EvaluationRunner"]
    RUNNER --> REPORT["run_reporting_job<br/>-> ReportBuilder + RunStore"]
    RUNNER --> NOTIFY["run_notification_job<br/>-> NotificationDispatcher"]
    RUNNER --> DRIFT["run_drift_job<br/>-> DriftEngine + RunStore"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class QUEUE,RUNNER port
```

**Why `JobQueue` is a port with one adapter today:** `InMemoryJobQueue`
is the zero-config default (an `asyncio.Queue` of pending job ids plus a
dict of canonical `Job` state), but `Worker` and `JobRunner` only ever
call the five methods `JobQueue` declares (`enqueue`, `dequeue`, `get`,
`list_jobs`, `mark_running`/`mark_succeeded`/`mark_failed`) — a future
Celery/RQ/Dramatiq-backed queue satisfying the same interface would need
zero changes to `Worker`, `JobRunner`, or any handler. Each handler is a
thin composition of an *unchanged* Phase 5-9 engine, mirroring exactly
how `veris.api.services` and `veris.pipeline.steps` each independently
compose the same engines for their own orchestration purpose.

## Caching

```mermaid
flowchart TB
    SETTINGS["CacheSettings.backend<br/>(explicit override)"] -->|"if set"| FACTORY["create_default_cache()"]
    PROFILE["veris.profiles.get_profile_defaults(environment).cache_backend<br/>(fallback)"] -->|"if backend unset"| FACTORY
    FACTORY --> MEMORY["MemoryCache<br/>(development/testing/demo default)"]
    FACTORY --> REDIS["RedisCache<br/>(staging/production default)"]

    CONFIGSVC["ConfigService.get_config()"] --> CACHEPORT["Cache"]
    MEMORY -.-> CACHEPORT
    REDIS -.-> CACHEPORT

    classDef port fill:#fff4e5,stroke:#c98a1f
    class CACHEPORT port
```

**Why a Redis failure never breaks a request:** every `RedisCache` method
catches `redis.RedisError` internally, logs a warning, and degrades to a
miss (`get`) or no-op (`set`/`delete`/`clear`) — a caller like
`ConfigService` never has to know or care which backend is active, or
whether it's currently reachable; passing no `Cache` at all (as every
Phase 11 test and any other current caller does) reproduces the exact
pre-Phase-12 behavior with no memoization.

## Operations: startup and graceful shutdown

```mermaid
sequenceDiagram
    participant Docker as docker compose up
    participant Redis
    participant App as app (create_app)
    participant Worker
    participant Nginx

    Docker->>Redis: start
    Redis-->>Docker: healthcheck passes
    Docker->>App: start (depends_on redis: healthy)
    App->>App: _configure_state() — build run_store, cache, dispatcher, pipeline
    App-->>Docker: healthcheck passes (GET /api/v1/health)
    Docker->>Worker: start (depends_on app, redis: healthy)
    Docker->>Nginx: start (depends_on app: healthy)

    Note over Docker,Nginx: --- serving traffic ---

    Docker->>App: docker compose down (SIGTERM, 30s grace period)
    App->>App: lifespan shutdown: SQLiteRunStore.database.dispose()
    Docker->>Worker: SIGTERM (30s grace period)
    Worker->>Worker: signal handler calls Worker.stop()
    Worker->>Worker: run_forever() returns after its current wait
```

**Why the grace period matters:** `stop_grace_period: 30s` (Part B) gives
`app` time to finish in-flight requests and dispose its database engine
cleanly, and gives `worker` time to let its signal handler flip
`Worker`'s internal `asyncio.Event` and exit `run_forever()`'s loop
between iterations — rather than Docker's default hard `SIGKILL` after a
short timeout, which would drop in-flight work.
