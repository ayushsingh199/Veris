# Persistent Storage

`RunStore` is a new, backend-agnostic port that sits *above* both
`evaluation` and `regression` — it persists complete runs and comparisons,
but neither of those packages depends on it. `SQLiteRunStore` is today's
only implementation; a PostgreSQL or DuckDB backend would be a new class
satisfying the same interface, with zero changes to any caller.

## RunStore and its SQLite backend

```mermaid
flowchart TB
    CALLER["Caller (script, CI gate,<br/>future report generator)"] --> STORE["RunStore (interface)"]
    STORE -.->|"today's only impl"| SQLITE

    subgraph SQLITE["SQLiteRunStore — composition, not inheritance"]
        WRITER["_RunWriter<br/>(save_run, tag_run, delete_run)"]
        READER["_RunReader<br/>(get_run, get_summary,<br/>get_artifact_manifest, get_run_metadata)"]
        QUERIES["_RunQueries<br/>(list/query_runs, latest,<br/>best, baseline, by_tag)"]
        COMPARISONS["_ComparisonStore<br/>(save/get/query_comparisons)"]
    end

    WRITER --> DB[("Database<br/>(engine + locked sessionmaker)")]
    READER --> DB
    QUERIES --> DB
    COMPARISONS --> DB

    DB --> TABLES[("runs · tasks · metrics · predictions<br/>artifacts · run_tags · comparisons · rule_results")]

    LEGACY["Legacy adapters<br/>(SQLiteRunRepository, SQLiteEvaluationRepository,<br/>SQLiteRunHistoryRepository)"] --> SQLITE
    SQLITE -.->|"also implements"| COMPREPO["ComparisonRepository<br/>(Phase 6 interface)"]

    classDef port fill:#fff4e5,stroke:#c98a1f
    class STORE,COMPREPO port
```

**Why composition, not one large class:** `SQLiteRunStore` is a ~140-line
facade — every method is one line that delegates to `_RunWriter`,
`_RunReader`, `_RunQueries`, or `_ComparisonStore`. Each of those is a
single-responsibility class under 200 lines, independently testable, and
sharing the same `Database` (engine + sessionmaker) via constructor
injection rather than inheritance.

## Transaction flow: `save_run`

```mermaid
sequenceDiagram
    participant Caller
    participant Writer as _RunWriter
    participant Session as SQLAlchemy Session
    participant SQLite

    Caller->>Writer: save_run(result, tags)
    Writer->>Session: session.get(RunRow, run_id)
    alt run_id already exists
        Session-->>Writer: existing row
        Writer-->>Caller: raise DuplicateRunError
    else run_id is new
        Writer->>Session: session.begin()
        Writer->>Session: add RunRow + TaskRow + MetricRows +<br/>PredictionRows + ArtifactRow + RunTagRows
        alt any insert fails
            Session->>SQLite: ROLLBACK
            Session-->>Writer: propagate original exception
            Writer-->>Caller: raise StorageError (no partial data)
        else all inserts succeed
            Session->>SQLite: COMMIT
            Session-->>Writer: success
            Writer-->>Caller: RunMetadata
        end
    end
```

**Why this is genuinely one transaction, not "mostly one transaction":**
every row — the run itself, its task config, every metric, every
prediction, its artifact manifest, and every tag — is added to a single
`Session` inside one `session.begin()` block. `session.begin()` is a
context manager: it commits on normal exit and rolls back and re-raises
on *any* exception, regardless of type — not just database errors. A
dedicated test (`test_save_run_rolls_back_on_failure`) proves this by
injecting a failure partway through row construction and asserting
`store.list_runs()` is empty afterward.

## Why one `SQLiteRunStore` instance is thread-safe

SQLite allows only one writer at a time, and an in-memory SQLite database
goes further: it's only reachable through the single physical connection
that created it, which `Database` shares across threads via SQLAlchemy's
`StaticPool`. Concurrent transactions issued directly against that shared
connection corrupt each other's state — this isn't a theoretical concern;
an early version of `Database.session()` reproduced exactly that failure
under a concurrent `ThreadPoolExecutor` test. The fix: `Database.session()`
holds an internal lock for the lifetime of each session, serializing all
access to a given `Database` instance. Every store method already opens
and closes its session within one call (never held across calls), so this
adds no risk of deadlock — just the same one-writer-at-a-time guarantee
SQLite itself enforces, made explicit at the application layer.
