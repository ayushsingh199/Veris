# Repository Pattern

The same port/adapter split is used everywhere a "collection of versioned
or persisted records" appears. Business logic depends only on the
abstract interface (left column); the concrete adapter (right column) is
the only thing that knows about YAML, JSON, or the filesystem.

```mermaid
flowchart LR
    subgraph Ports["Abstract ports (business logic depends on these)"]
        PR["PromptRepository"]
        GDR["GoldenDatasetRepository"]
        AR["ArtifactRepository"]
        RHR["RunHistoryRepository"]
        RR["RunRepository"]
        ER["EvaluationRepository"]
        CR["ComparisonRepository"]
        RS["RunStore (Phase 7, new)"]
    end

    subgraph FSAdapters["Filesystem adapters"]
        YAML["YamlPromptRepository"]
        JSON["JsonGoldenDatasetRepository"]
        FS["FileSystemArtifactRepository"]
        ARH["ArtifactRunHistoryRepository<br/>(built on ArtifactRepository)"]
    end

    subgraph SQLAdapters["SQLite adapters (Phase 7)"]
        SQLSTORE["SQLiteRunStore"]
        SQLRUN["SQLiteRunRepository"]
        SQLEVAL["SQLiteEvaluationRepository"]
        SQLHIST["SQLiteRunHistoryRepository"]
    end

    PR --> YAML
    GDR --> JSON
    AR --> FS
    RHR --> ARH
    RHR --> SQLHIST
    RR --> SQLRUN
    ER --> SQLEVAL
    CR --> SQLSTORE
    RS --> SQLSTORE
    SQLRUN -.->|"delegates to"| SQLSTORE
    SQLEVAL -.->|"delegates to"| SQLSTORE
    SQLHIST -.->|"delegates to"| SQLSTORE

    classDef port fill:#fff4e5,stroke:#c98a1f
    class PR,GDR,AR,RHR,RR,ER,CR,RS port
```

**Every port now has a concrete implementation.** `RunRepository` and
`EvaluationRepository` (Phase 5) and `ComparisonRepository` (Phase 6) were
deliberately left unimplemented until there was a real persistence backend
to write against — that backend is `SQLiteRunStore` (Phase 7). Rather than
duplicating persistence logic three more times, `SQLiteRunRepository`,
`SQLiteEvaluationRepository`, and `SQLiteRunHistoryRepository` are thin
adapters that delegate every method to a shared `SQLiteRunStore` instance,
translating storage-specific exceptions back into each interface's own
exception types. `ArtifactRepository` still only has its filesystem
adapter — Phase 7 doesn't require duplicating that one, since `RunStore`
already covers the same ground for anything that wants SQLite-backed
artifacts.
