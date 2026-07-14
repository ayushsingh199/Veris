# Veris Studio: Frontend Architecture

`frontend/` is a standalone Next.js 15 (App Router) product that talks to
`veris.api` over HTTP — nothing in `src/veris/` imports from or knows about
it. Deleting `frontend/` entirely would leave the whole backend platform
(Phases 1-12) fully functional, exactly like every other additive layer
in this system.

## Layered architecture

```mermaid
flowchart TB
    subgraph APP["app/ (Next.js App Router)"]
        MARKETING["(marketing)/page.tsx<br/>landing page"]
        APPSHELL["(app)/layout.tsx<br/>sidebar + topbar + command palette"]
        PAGES["(app)/{dashboard,runs,regressions,<br/>prompts,datasets,reports,notifications,settings}"]
    end

    subgraph UI["components/"]
        SHADCN["ui/ — shadcn/ui primitives"]
        DESIGNSYS["design-system/ — MetricCard, DataTable,<br/>StatusBadge, CommandPalette, Sidebar, ..."]
        CHARTS["charts/ — PlotlyChart wrapper + trend/comparison charts"]
        DIFF["diff/ — TextDiff (word-level LCS)"]
        LANDING["landing/ — Hero, Features, FAQ, Footer, ..."]
    end

    subgraph STATE["hooks/ (TanStack Query)"]
        HOOKS["useRuns, useRegressions, usePrompts,<br/>useDatasets, useReports, useNotifications, ..."]
    end

    subgraph API_LAYER["services/ (API client layer)"]
        BASE["api-client.ts — the one apiFetch()"]
        CLIENTS["RunClient, RegressionClient, PromptClient,<br/>DatasetClient, ReportClient, ..."]
    end

    subgraph CROSS["lib/ + providers/ + types/"]
        LIB["format.ts, metrics.ts, constants.ts, utils.ts"]
        PROV["QueryProvider, ThemeProvider, AuthProvider"]
        TYPES["types/api.ts — mirrors every API schema"]
    end

    PAGES --> DESIGNSYS
    PAGES --> CHARTS
    PAGES --> HOOKS
    MARKETING --> LANDING
    APPSHELL --> DESIGNSYS
    HOOKS --> CLIENTS
    CLIENTS --> BASE
    BASE -->|"HTTP + X-API-Key"| REST["veris.api REST endpoints"]
    DESIGNSYS --> UI
    PAGES -.-> LIB
    PAGES -.-> TYPES
    APPSHELL -.-> PROV

    classDef port fill:#fff4e5,stroke:#c98a1f
    class BASE port
```

**Why components never call `fetch()` directly:** every request funnels
through `services/api-client.ts`'s single `apiFetch()` function — auth
header injection, error shaping (`ApiError`), and query-param
serialization live in exactly one place. A typed client
(`RunClient`, `PromptClient`, ...) wraps `apiFetch()` per resource; a
TanStack Query hook (`useRuns`, `usePrompts`, ...) wraps each client
method with caching, retry, and background refetch. Pages consume hooks,
never clients or `apiFetch` directly — the same three-layer discipline
`veris.api`'s own `routers -> services -> engines` split uses on the
backend.

## HTTP request lifecycle

```mermaid
sequenceDiagram
    participant Page as Page component
    participant Hook as TanStack Query hook
    participant Client as Typed client (e.g. RunClient)
    participant Fetch as apiFetch()
    participant API as veris.api (FastAPI)

    Page->>Hook: useRuns({ limit: 25 })
    Hook->>Client: RunClient.list(params)
    Client->>Fetch: apiFetch("/api/v1/runs", { searchParams })
    Fetch->>Fetch: read X-API-Key from localStorage, build URL
    Fetch->>API: GET /api/v1/runs?limit=25
    API-->>Fetch: 200 PaginatedResponse<RunSummary>
    Fetch-->>Client: parsed JSON
    Client-->>Hook: typed result
    Hook-->>Page: { data, isLoading, error } (cached, auto-refetched)
```

**Why the API key lives in `localStorage`, not a cookie or server
session:** Veris Studio is a single client-rendered SPA-style app talking
directly to a REST API that itself supports `auth_mode=none` by default
(Phase 11) — there is no frontend login flow to build, only an optional
shared key a caller attaches to protected requests. `AuthProvider`
exposes it as React context; `ErrorState` renders a clear "Authentication
required" message on any `401`, and Settings has a one-field form to set
or clear it.

## Design system

Every reusable piece lives under `components/design-system/` — `MetricCard`,
`StatusBadge` (`SeverityBadge`/`RunStatusBadge`), `DataTable` (sortable,
semantic `<table>`), `VirtualizedList` (windowed rendering for large
lists via `@tanstack/react-virtual`), `SearchBox`, `EmptyState`,
`ErrorState`, `PageHeader` (breadcrumb + title + actions), `Sidebar`/
`Topbar`, `CommandPalette` (`cmdk`, ⌘K), `KeyboardShortcutsDialog`,
`ThemeToggle`, `Pagination`, `ActivityTimeline`, `DemoBanner`, and
`PageTransition` (Framer Motion route fades). `components/ui/` holds
shadcn/ui's own generated primitives (`Button`, `Card`, `Dialog`, `Tabs`,
`Table`, ...) — the design-system layer composes these, never
duplicates them.

## Why this is scalable

- **New resource = new client + hook, not a rewritten page.** Adding a
  tenth REST resource means one `services/x-client.ts` file and one
  `hooks/use-x.ts` file; every existing page pattern (list + detail,
  search + filter + paginate) is already a reusable shape.
- **One error path.** `ApiError` from `api-client.ts` is the only error
  type any hook can throw; `ErrorState` renders all of them consistently,
  including the 401 case, without each page reimplementing error UI.
- **One cache invalidation point.** Mutations (`useDeleteRun`,
  `useCreateEvaluation`, `useRunPipeline`) invalidate query keys via
  TanStack Query's `queryClient.invalidateQueries`, not manual refetch
  wiring scattered across components.
- **Demo Mode proves the seam is real.** `scripts/seed_demo_data.py` runs
  the exact same `EvaluationPipeline` (Phase 10) against the mock
  provider to populate `demo/veris.db` — the frontend never knows or
  cares whether the API behind it is demo data or a live deployment.
