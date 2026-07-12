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
    end

    subgraph Adapters["Concrete adapters (today)"]
        YAML["YamlPromptRepository"]
        JSON["JsonGoldenDatasetRepository"]
        FS["FileSystemArtifactRepository"]
        ARH["ArtifactRunHistoryRepository<br/>(built on ArtifactRepository)"]
    end

    subgraph Future["Deliberately unimplemented (Phase 5/6)"]
        SQLITE["future SQLite (or other) backend"]
    end

    PR --> YAML
    GDR --> JSON
    AR --> FS
    RHR --> ARH
    RR -.->|"no concrete impl yet"| SQLITE
    ER -.->|"no concrete impl yet"| SQLITE
    CR -.->|"no concrete impl yet"| SQLITE

    classDef port fill:#fff4e5,stroke:#c98a1f
    classDef future fill:#f3f3f3,stroke:#999,stroke-dasharray: 4 3
    class PR,GDR,AR,RHR,RR,ER,CR port
    class SQLITE future
```

**Why some ports have no adapter yet:** `RunRepository` and
`EvaluationRepository` (Phase 5) and `ComparisonRepository` (Phase 6) are
defined so a future database-backed implementation is a drop-in class —
but nothing in the current phases *requires* long-term persistence beyond
the filesystem artifacts already written, so building that adapter now
would be speculative. `RunHistoryRepository` gets a concrete adapter today
specifically because baseline strategies must work against real data to
be testable — that's a hard requirement, not a nice-to-have.
