<div align="center">

<img src="frontend/public/logo.svg" width="64" height="64" alt="Veris logo" />

# Veris

### CI for your prompts.

**Veris catches LLM regressions before your users do** — a self-hosted
platform that evaluates every prompt/model change against a golden
dataset, diffs it against the last known-good baseline, and blocks the
merge, posts to Slack, and renders a dashboard when something breaks.

[![CI](https://github.com/ayushsingh199/Veris/actions/workflows/ci.yml/badge.svg)](https://github.com/ayushsingh199/Veris/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white)
![mypy](https://img.shields.io/badge/mypy-strict-2A6DB2)
![Tests](https://img.shields.io/badge/tests-1205%20passing-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-99%25-brightgreen)
![Next.js](https://img.shields.io/badge/Next.js-15-black?logo=nextdotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white)

[Quickstart](#-quickstart) · [Live Demo Mode](#-demo-mode-no-api-key-required) · [Architecture](#-architecture) · [Docs](#-documentation) · [Roadmap](#-roadmap)

<br />

<img src="docs/demo/veris-demo.gif" width="820" alt="Veris Studio product walkthrough — landing page, command palette, regression viewer, and HTML report" />

<sub>👆 Landing page → ⌘K command palette → regression viewer → HTML report. See <a href="docs/demo/README.md">docs/demo/</a> for capture instructions if this hasn't been recorded yet.</sub>

</div>

<br />

---

## Table of contents

- [What is Veris?](#what-is-veris)
- [See it in action](#-see-it-in-action)
- [Why Veris exists](#-why-veris-exists)
- [Features](#-features)
- [Architecture](#-architecture)
- [The regression-detection lifecycle](#-the-regression-detection-lifecycle)
- [Tech stack](#-tech-stack)
- [Project structure](#-project-structure)
- [Demo Mode (no API key required)](#-demo-mode-no-api-key-required)
- [Documentation](#-documentation)
- [Quality & testing](#-quality--testing)
- [Quickstart](#-quickstart)
- [Roadmap](#-roadmap)
- [Contributing](#-contributing)

---

## What is Veris?

Every LLM-powered product eventually ships a prompt tweak, a model
upgrade, or a temperature change that quietly makes things worse — and
nothing in a standard CI pipeline catches it, because standard CI checks
code, not model behavior.

**Veris is that missing check.** Point it at a versioned prompt, a golden
dataset, and an LLM provider; it runs the evaluation, compares the result
against your last known-good baseline, scores the regression severity,
and — if you wire it into CI — blocks the pull request, comments with a
metric-delta table, and pages the team, all before a bad prompt reaches
production.

It's a single Python backend (`src/veris/`, 14 composable subsystems)
plus a Next.js 15 product frontend (`frontend/`, **Veris Studio**),
built end-to-end in 13 phases of strict clean architecture — every
engine is a plain, swappable interface, every provider is a plugin, and
every test in the entire suite runs against a deterministic mock LLM, so
the whole platform is fully exercisable with **zero API keys and zero
network access**.

---

## 🎬 See it in action

### 🎥 Product walkthrough

<div align="center">

**A full narrated walkthrough is coming soon.**
In the meantime, [`make demo`](#-demo-mode-no-api-key-required) gets you the
same experience running locally in under two minutes — no API key needed.

<!-- Replace with an embedded Loom/YouTube link once recorded, e.g.:
[![Watch the walkthrough](docs/demo/veris-demo.gif)](https://www.youtube.com/watch?v=REPLACE_ME)
-->

</div>

### Screenshots

<details open>
<summary><strong>Landing page & dashboard</strong></summary>
<br />

| Landing page | Executive dashboard |
|---|---|
| ![Landing page](docs/screenshots/landing-page.png) | ![Dashboard](docs/screenshots/dashboard.png) |

</details>

<details>
<summary><strong>Regression viewer (flagship screen) & run explorer</strong></summary>
<br />

| Regression viewer — side-by-side diff | Run explorer |
|---|---|
| ![Regression viewer](docs/screenshots/regression-viewer.png) | ![Run explorer](docs/screenshots/run-explorer.png) |

</details>

<details>
<summary><strong>Prompt browser, dataset explorer & reports</strong></summary>
<br />

| Prompt version diff | Golden dataset explorer | HTML report preview |
|---|---|---|
| ![Prompt browser](docs/screenshots/prompt-browser.png) | ![Dataset explorer](docs/screenshots/dataset-explorer.png) | ![Reports](docs/screenshots/reports.png) |

</details>

<details>
<summary><strong>Notifications, settings & CI pipeline</strong></summary>
<br />

| Notification timeline | Settings & diagnostics | GitHub PR check + comment |
|---|---|---|
| ![Notifications](docs/screenshots/notifications.png) | ![Settings](docs/screenshots/settings.png) | ![Pipeline](docs/screenshots/pipeline.png) |

</details>

> Screenshots and GIFs above are placeholders wired to real, versioned
> paths (`docs/demo/`, `docs/screenshots/`) — see each folder's README for
> exactly what to capture. They render as broken images until the assets
> are added; nothing else about this README depends on that.

---

## 🤔 Why Veris exists

- **Prompt regressions are invisible by default.** A prompt edit that
  drops accuracy 8% on an edge case passes every existing test — `pytest`
  has no opinion on LLM output quality. Something has to actually run the
  golden dataset through both prompt versions and compare.
- **"Looks fine in the playground" doesn't scale.** Manually eyeballing a
  handful of outputs after a change catches the obvious breaks and misses
  everything else — the sarcastic email, the mixed-language one, the
  multi-issue ticket.
- **Model upgrades are regressions too.** Swapping `gpt-4o` for a newer
  model, or changing `temperature`, is exactly the same risk surface as
  editing the prompt text — Veris treats them identically, because
  `EvaluationTask.model` is independent of the prompt file.
- **CI for code doesn't cover CI for behavior.** Linting and unit tests
  verify the code that *calls* the LLM is correct. They say nothing about
  whether the LLM's *answers* got worse. Veris is the second CI pipeline
  every LLM product eventually needs, whether or not it has one yet.
- **Silent, gradual degradation is the sneakiest failure mode.** A
  single bad run is easy to notice; a slow week-over-week accuracy decay
  is not — which is why Veris ships a dedicated `DriftEngine` on top of
  its per-run regression checks, not just a pass/fail gate.

---

## ✨ Features

<table>
<tr>
<td width="33%" valign="top">

### 🧬 Versioned prompts & datasets
Prompts (`prompts/*.yaml`) and golden datasets (`golden_dataset/*.json`)
are immutable, validated, git-tracked data — never edited in place, only
appended. Cross-file validation catches duplicate versions and
filename/version drift before anything runs.

</td>
<td width="33%" valign="top">

### 🔌 Provider-agnostic LLM layer
`LLMClient` is the only interface application code depends on.
`OpenAIProvider`, `AnthropicProvider`, and a deterministic `MockProvider`
all self-register — swap providers with one env var, never a code change.

</td>
<td width="33%" valign="top">

### 🧪 Task-agnostic evaluation engine
`EvaluationRunner` never imports anything email-specific — task
knowledge lives entirely behind a `TaskHandler` port. Six pluggable
metrics (accuracy, category accuracy, latency, tokens, cost, LLM-judge
similarity) score every run.

</td>
</tr>
<tr>
<td width="33%" valign="top">

### 📉 Regression detection engine
Diffs a baseline run against a candidate — five baseline-selection
strategies, five pluggable regression rules, a rank-registry severity
system (`PASS`/`WARNING`/`CRITICAL`) — and never re-runs a prediction or
recomputes a metric; it only reads what evaluation already produced.

</td>
<td width="33%" valign="top">

### 💾 Backend-agnostic persistence
`RunStore` is a port; `SQLiteRunStore` is its first adapter — eight
normalized tables, real foreign keys, cascade deletes, single-transaction
writes, and a locking strategy proven under concurrent load.

</td>
<td width="33%" valign="top">

### 📊 Standalone HTML reporting
`ReportBuilder` turns a run (plus an optional regression + history) into
a dependency-free HTML dashboard — nine sections, eight Plotly charts,
dark mode, diff-highlighted rows — that opens from disk with zero CDN
calls. JSON and Markdown export too.

</td>
</tr>
<tr>
<td width="33%" valign="top">

### 🔔 Notifications & drift detection
Four channels (Slack, generic webhook, console, mock), five alert
policies, cooldown/rate-limit deduplication, daily digests, and a
`DriftEngine` that catches gradual, sustained degradation a single-run
check would miss entirely.

</td>
<td width="33%" valign="top">

### ⚙️ CI/CD integration
`veris.pipeline` orchestrates evaluation → regression → storage →
reporting → notification into one CI run, reports back to GitHub via a
pluggable `SCMProvider` (PR comments, commit status, check runs), and
ships four ready-to-use GitHub Actions workflows.

</td>
<td width="33%" valign="top">

### 🌐 Versioned REST API
`veris.api` (FastAPI) exposes every subsystem above through
`/api/v1/*` — typed routers, application services, API-key auth,
structured middleware, Prometheus metrics, and full OpenAPI docs.

</td>
</tr>
<tr>
<td width="33%" valign="top">

### 🚀 Production deployment
A six-service Docker Compose topology (`app`, `worker`, `redis`,
`nginx`, `prometheus`, `grafana`), a backend-agnostic background job
system, a `Cache` port (memory/Redis), health checks, and graceful
shutdown.

</td>
<td width="33%" valign="top">

### 🖥️ Veris Studio (frontend)
A Next.js 15 + React 19 product experience: executive dashboard, a
GitHub-Actions-style run explorer, a flagship side-by-side regression
diff viewer, prompt/dataset browsers, and a Raycast-style ⌘K palette.

</td>
<td width="33%" valign="top">

### 🎮 Demo Mode
The entire product — every screen, every chart, every regression —
runs against pre-seeded, committed sample data. No OpenAI/Anthropic key,
no network access, no setup beyond `make demo`.

</td>
</tr>
</table>

---

## 🏗 Architecture

Veris is built in strict layers, one per phase, each depending only on
the layers beneath it — `regression` never imports `reporting`,
`notifications` never recomputes a metric, and `pipeline`/`api` are pure
composition roots that orchestrate everything below without any lower
layer knowing they exist. Deleting `veris.pipeline` or `veris.api`
entirely would leave every earlier layer fully functional.

<details open>
<summary><strong>System architecture</strong></summary>

```mermaid
flowchart TB
    subgraph Client["Client layer"]
        STUDIO["Veris Studio<br/>Next.js 15 · React 19"]
        CI["CI/CD<br/>GitHub Actions"]
        CLI["veris CLI"]
    end

    subgraph API["veris.api — FastAPI"]
        ROUTERS["Routers · /api/v1/*"]
        SERVICES["Application services"]
    end

    subgraph Engines["Core engines"]
        EVAL["EvaluationRunner"]
        REG["RegressionEngine"]
        REPORT["ReportBuilder"]
        NOTIFY["NotificationDispatcher"]
        PIPE["EvaluationPipeline"]
    end

    subgraph Data["Versioned data (git-tracked)"]
        PROMPTS["prompts/*.yaml"]
        DATASET["golden_dataset/*.json"]
    end

    subgraph Storage["Persistence"]
        RUNSTORE["RunStore"]
        DB[("SQLite · 8 tables")]
        CACHE["Cache · Memory / Redis"]
        JOBS["Job queue + Worker"]
    end

    STUDIO -->|HTTPS| ROUTERS
    CI -->|"python -m veris.pipeline"| PIPE
    CLI --> ROUTERS
    CLI --> PIPE

    ROUTERS --> SERVICES
    SERVICES --> EVAL
    SERVICES --> REG
    SERVICES --> REPORT
    SERVICES --> NOTIFY
    SERVICES --> PIPE

    PROMPTS --> EVAL
    DATASET --> EVAL

    EVAL --> RUNSTORE
    REG --> RUNSTORE
    RUNSTORE --> DB
    SERVICES --> CACHE
    PIPE --> JOBS

    PIPE --> EVAL
    PIPE --> REG
    PIPE --> REPORT
    PIPE --> NOTIFY

    classDef data fill:#e8f0fe,stroke:#4a6fa5
    class PROMPTS,DATASET,DB data
```

Full diagram with every phase-by-phase dependency:
[`docs/architecture/overall-architecture.md`](docs/architecture/overall-architecture.md).

</details>

<details>
<summary><strong>Evaluation flow</strong></summary>

```mermaid
sequenceDiagram
    participant T as EvaluationTask
    participant R as EvaluationRunner
    participant H as TaskHandler
    participant L as LLMFactory
    participant E as PredictionExecutor
    participant M as Metric plugins
    participant A as ArtifactRepository

    T->>R: run(task)
    R->>H: load_dataset()
    R->>L: create(provider)
    R->>E: execute(records, client)
    E-->>R: PredictionRecord[]
    R->>M: evaluate(predictions)
    M-->>R: MetricResult[]
    R->>A: save(predictions, metrics, summary)
    A-->>R: ArtifactManifest
```

Details: [`docs/architecture/evaluation-pipeline.md`](docs/architecture/evaluation-pipeline.md)
· [`docs/architecture/provider-architecture.md`](docs/architecture/provider-architecture.md)

</details>

<details>
<summary><strong>Regression engine</strong></summary>

```mermaid
flowchart LR
    CAND["Candidate run"] --> ENGINE["RegressionEngine.compare()"]
    BASE["BaselineStrategy"] -->|resolves baseline| ENGINE
    ENGINE --> DIFF["DiffEngine.diff()"]
    DIFF --> DELTA["MetricDelta[] + PredictionDelta[]"]
    DELTA --> RULES["RegressionRule plugins<br/>accuracy · latency · cost · judge · tokens"]
    RULES --> SEV["combine_severities()"]
    SEV --> RESULT["RegressionResult<br/>PASS · WARNING · CRITICAL"]
```

Details: [`docs/architecture/regression-engine.md`](docs/architecture/regression-engine.md)

</details>

<details>
<summary><strong>Reporting pipeline</strong></summary>

```mermaid
flowchart LR
    REQ["ReportRequest"] --> SECTIONS["9 section builders"]
    REQ --> CHARTS["8 Plotly charts"]
    SECTIONS --> VM["ReportViewModel"]
    CHARTS --> VM
    VM --> RENDER["HtmlRenderer · Jinja2"]
    RENDER --> OUT["Standalone HTML / JSON / Markdown"]
```

Details: [`docs/architecture/reporting-layer.md`](docs/architecture/reporting-layer.md)

</details>

<details>
<summary><strong>Notification & drift detection</strong></summary>

```mermaid
flowchart LR
    REG["RegressionResult"] --> CTX["AlertContext"]
    DRIFT["DriftEngine"] --> CTX
    CTX --> POLICIES["5 AlertPolicies"]
    POLICIES --> DEDUP["Deduplicator<br/>cooldown + rate limit"]
    DEDUP --> DISPATCH["NotificationDispatcher"]
    DISPATCH --> SLACK["Slack"]
    DISPATCH --> WEBHOOK["Webhook"]
    DISPATCH --> CONSOLE["Console"]
```

Details: [`docs/architecture/notification-platform.md`](docs/architecture/notification-platform.md)

</details>

<details>
<summary><strong>CI/CD pipeline steps</strong></summary>

```mermaid
flowchart TB
    LP["LoadPromptStep"] --> LD["LoadDatasetStep"]
    LD --> EV["EvaluationStep"]
    EV --> RS["RegressionStep"]
    RS --> PS["PersistenceStep"]
    PS --> RP["ReportingStep"]
    RP --> NS["NotificationStep"]
    NS --> SCM["SCMProvider<br/>PR comment · check run · status"]
```

Details: [`docs/architecture/pipeline-platform.md`](docs/architecture/pipeline-platform.md)

</details>

<details>
<summary><strong>API request flow</strong></summary>

```mermaid
sequenceDiagram
    participant C as Client
    participant M as Middleware<br/>RequestID / Observability / Security
    participant R as Router
    participant S as Service
    participant Eng as Engine

    C->>M: HTTP request
    M->>R: typed request
    R->>S: domain call
    S->>Eng: compose existing engine
    Eng-->>S: domain model
    S-->>R: domain model
    R-->>C: typed response
```

Details: [`docs/architecture/api-platform.md`](docs/architecture/api-platform.md)

</details>

<details>
<summary><strong>Database schema</strong></summary>

```mermaid
erDiagram
    RUNS ||--o{ METRICS : has
    RUNS ||--o{ PREDICTIONS : has
    RUNS ||--o{ ARTIFACTS : has
    RUNS ||--o{ RUN_TAGS : "tagged by"
    RUNS ||--|| TASKS : describes
    RUNS ||--o{ COMPARISONS : "baseline or candidate"
    COMPARISONS ||--o{ RULE_RESULTS : has
```

Details: [`docs/architecture/persistent-storage.md`](docs/architecture/persistent-storage.md)

</details>

<details>
<summary><strong>Frontend layered architecture</strong></summary>

```mermaid
flowchart TB
    APP["App Router pages<br/>(marketing) · (app)"] --> HOOKS["TanStack Query hooks"]
    HOOKS --> SERVICES["Typed API services"]
    SERVICES -->|fetch| API["veris.api REST"]
    APP --> DS["Design system<br/>shadcn/ui + Tailwind v4"]
```

Details: [`docs/architecture/frontend-platform.md`](docs/architecture/frontend-platform.md)

</details>

---

## 🔁 The regression-detection lifecycle

```mermaid
flowchart LR
    A["📝 Prompt or model change"] --> B["⚙️ Pipeline triggered"]
    B --> C["🧪 Evaluation<br/>golden dataset × LLM"]
    C --> D["📉 Regression detection<br/>baseline vs. candidate"]
    D --> E["💾 Persistent storage<br/>SQLite"]
    E --> F["📄 Report<br/>HTML / JSON / Markdown"]
    F --> G["🔔 Notification<br/>Slack / webhook / console"]
    G --> H["📈 Veris Studio dashboard"]
```

Every arrow above is a real, composed call — `veris.pipeline` runs this
exact sequence end to end on every pull request, and each stage is also
independently callable (evaluate without notifying, report without
comparing, etc.) since nothing downstream is a hard dependency of
anything upstream.

---

## 🧱 Tech stack

<table>
<tr>
<th width="50%">Backend</th>
<th width="50%">Frontend — Veris Studio</th>
</tr>
<tr valign="top">
<td>

| Layer | Choice |
|---|---|
| Language | Python 3.11 |
| Web framework | FastAPI + Uvicorn |
| Data validation | Pydantic v2 / pydantic-settings |
| ORM | SQLAlchemy 2.x (declarative, `Mapped`) |
| Default database | SQLite |
| Cache | In-memory / Redis (pluggable) |
| Templating & reports | Jinja2 + Plotly |
| HTTP client | httpx |
| Metrics | prometheus-client |
| Linting / formatting | Ruff + Black |
| Type checking | mypy (strict mode) |
| Testing | pytest + pytest-asyncio + pytest-cov |
| Package/env management | uv |

</td>
<td>

| Layer | Choice |
|---|---|
| Framework | Next.js 15 (App Router) |
| Language | TypeScript 5 |
| UI runtime | React 19 |
| Styling | Tailwind CSS v4 |
| Components | shadcn/ui + Radix UI primitives |
| Data fetching | TanStack Query 5 |
| Virtualization | TanStack Virtual |
| Charts | Plotly.js (`react-plotly.js`) |
| Animation | Framer Motion |
| Forms & validation | React Hook Form + Zod |
| Command palette | cmdk |
| Toasts / theming | Sonner + next-themes |
| Testing | Vitest + Testing Library + happy-dom |
| Linting / types | ESLint 9 + `tsc --noEmit` |

</td>
</tr>
</table>

---

## 📁 Project structure

<details>
<summary><strong>Expand full tree</strong></summary>

```
.
├── prompts/                  # Versioned prompt YAML (v1.yaml, v2.yaml, ...)
├── golden_dataset/            # Versioned golden dataset JSON (100 hand-authored records)
├── src/veris/                 # Application package — 14 composable subsystems
│   ├── prompts/                  # Prompt versioning (port/adapter, validator, loader)
│   ├── golden_dataset/            # Golden dataset system (mirrors prompts/)
│   ├── llm/                        # Provider-agnostic LLM abstraction + email classifier
│   ├── evaluation/                  # Task-agnostic evaluation engine + pluggable metrics
│   ├── regression/                   # Baseline strategies, diff engine, pluggable rules
│   ├── storage/                       # RunStore port + SQLite backend (8 tables)
│   ├── reporting/                      # ReportBuilder, 9 sections, 8 Plotly charts
│   ├── notifications/                   # Channels, alert policies, DriftEngine, digest
│   ├── pipeline/                         # CI/CD orchestration + SCM (GitHub) abstraction
│   ├── api/                               # FastAPI service layer — routers/services/schemas
│   ├── cache/                              # Cache port — Memory / Redis
│   ├── jobs/                                # Background job queue + Worker
│   ├── observability/                        # Tracing hooks + runtime diagnostics
│   └── cli/                                   # The `veris` console script
├── docs/architecture/          # Mermaid architecture diagrams (GitHub-rendered)
├── docs/demo/ · docs/screenshots/  # README media — capture specs + placeholders
├── deploy/                     # nginx / prometheus / grafana configs for Docker Compose
├── frontend/                   # Veris Studio — Next.js 15 product frontend
│   └── src/{app,components,hooks,services,lib,providers,types,styles}/
├── scripts/seed_demo_data.py    # Generates demo/veris.db + demo/reports/ (mock provider)
├── demo/                          # Bundled Demo Mode data (committed)
├── tests/                          # Test suite (mirrors src/ layout, 1205 tests)
├── .github/workflows/                # ci · evaluate · report · nightly · release
├── Dockerfile · docker-compose.yml    # Multi-stage image + 6-service topology
├── pyproject.toml · Makefile           # Dependencies, tool config, dev commands
```

Full annotated tree (every file, one line each): see the file history of
this README, or browse [`src/veris/`](src/veris/) directly — the package
layout *is* the documentation, by design.

</details>

---

## 🎮 Demo Mode (no API key required)

Veris Studio's entire experience — every chart, every regression, every
report — can run against real, committed sample data, with **no
OpenAI/Anthropic key and no network access**.

```bash
# Terminal 1 — seed + serve the API against demo data
make demo-seed   # generates demo/veris.db + demo/reports/*.html (mock provider)
make demo        # serves the API against that demo database

# Terminal 2 — run the frontend in demo mode
make frontend-install
make frontend-dev        # NEXT_PUBLIC_DEMO_MODE=true — shows the "simulated data" banner
```

[`scripts/seed_demo_data.py`](scripts/seed_demo_data.py) doesn't fake
anything — it runs the real, unmodified `EvaluationPipeline` four times
against the deterministic mock LLM provider and the actual, committed
`prompts/`/`golden_dataset/` (two runs on prompt `v1`, one on `v2`),
producing genuine regression comparisons from whatever the mock
provider's prompt-seeded output actually differs on between versions.
`demo/veris.db` and `demo/reports/*.html` are committed, so a fresh clone
is immediately browsable.

---

## 📚 Documentation

| Doc | Covers |
|---|---|
| [`docs/architecture/README.md`](docs/architecture/README.md) | Index of every diagram below |
| [Overall architecture](docs/architecture/overall-architecture.md) | How all 14 subsystems fit together, phase by phase |
| [Evaluation pipeline](docs/architecture/evaluation-pipeline.md) | What happens inside `EvaluationRunner.run()` |
| [Provider architecture](docs/architecture/provider-architecture.md) | `LLMFactory` and the provider registry |
| [Regression engine](docs/architecture/regression-engine.md) | Baseline resolution, diffing, rule evaluation |
| [Repository pattern](docs/architecture/repository-pattern.md) | The port/adapter pattern used across every subsystem |
| [Persistent storage](docs/architecture/persistent-storage.md) | `RunStore`, SQLite schema, transactions |
| [Reporting layer](docs/architecture/reporting-layer.md) | View-model pipeline, chart pipeline, HTML generation |
| [Notification platform](docs/architecture/notification-platform.md) | Alert lifecycle, drift detection, dedup/digest |
| [CI/CD & SCM platform](docs/architecture/pipeline-platform.md) | Pipeline flow, SCM abstraction, GitHub workflows |
| [FastAPI service layer](docs/architecture/api-platform.md) | API architecture, request lifecycle, DI, middleware |
| [Deployment platform](docs/architecture/deployment-platform.md) | Docker Compose topology, jobs, caching, lifecycle |
| [Frontend platform](docs/architecture/frontend-platform.md) | Next.js layered architecture, API client, design system |

---

## ✅ Quality & testing

Every claim below is enforced in CI, not just written down here.

| | Backend | Frontend |
|---|---|---|
| **Tests** | 1,205 passing (pytest) | 31 passing (Vitest + Testing Library) |
| **Coverage** | 99% (branch coverage included) | — |
| **Type safety** | mypy, **strict mode**, 541 source files, zero `Any` escapes | `tsc --noEmit`, zero errors |
| **Linting** | Ruff (`E`,`W`,`F`,`I`,`UP`,`B`,`C4`,`SIM`,`RUF`) + Black | ESLint 9 (`next/core-web-vitals`, `next/typescript`) |
| **CI** | `.github/workflows/ci.yml` on every push/PR to `main` | Same workflow, frontend job |
| **Containerized** | Multi-stage `Dockerfile`, 6-service `docker-compose.yml` | Built via `next build` |
| **Pre-commit hooks** | trailing-whitespace, ruff, black, mypy, merge-conflict, large-file | — |

No test in the repository — backend or frontend — ever calls a real LLM
provider, a real Slack webhook, or a real GitHub API. Every external
dependency (`LLMClient`, `NotificationChannel`, `SCMProvider`) is a port
with an in-memory/mock adapter, and that mock is what the entire test
suite exercises.

```bash
make check     # backend: ruff + black --check + mypy + pytest
cd frontend && npm run lint && npm run type-check && npm run test && npm run build
```

---

## 🚀 Quickstart

**Requirements:** Python 3.11 · [uv](https://docs.astral.sh/uv/) · Node.js (for the frontend) · Docker (optional)

```bash
# 1. Backend — install and verify
uv python install 3.11
uv sync
cp .env.example .env
make check              # lint + typecheck + test — all green out of the box

# 2. Run the API (mock LLM provider, no key needed)
make serve              # -> http://127.0.0.1:8000/docs

# 3. Run Veris Studio against it
cd frontend
npm install
cp .env.example .env.local
npm run dev              # -> http://localhost:3000
```

Prefer a guided tour with real (if synthetic) data instead? Jump to
[Demo Mode](#-demo-mode-no-api-key-required) — it's the fastest path to
seeing every screen populated.

**Docker, one command:**

```bash
make docker-build && make docker-up   # app + worker + redis + nginx + prometheus + grafana
```

---

## 🗺 Roadmap

Veris was built in 13 sequential phases, each shipped complete —
formatted, linted, type-checked, tested, and documented — before the
next began.

| Phase | Delivered |
|---|---|
| **1** ✅ | Project scaffolding — `uv`, Ruff, Black, mypy strict, pytest, Docker, CI, pre-commit |
| **2** ✅ | Versioned prompt storage — `PromptRepository` port, YAML adapter, validator, loader |
| **3** ✅ | LLM abstraction — `LLMClient`, retry policy, pricing, tokenizer, `CustomerSupportClassifier` |
| **4** ✅ | Provider registry/factory (OpenAI · Anthropic · Mock) + 100-record hand-curated golden dataset |
| **5** ✅ | Task-agnostic `EvaluationRunner` — pluggable `TaskHandler`s, 6 metrics, artifact persistence |
| **6** ✅ | Regression engine — run history, 5 baseline strategies, `DiffEngine`, 5 rules, severity ranks |
| **7** ✅ | `RunStore` persistence port + `SQLiteRunStore` — 8 normalized tables, transactional writes |
| **8** ✅ | `veris.reporting` — standalone HTML/JSON/Markdown reports, 9 sections, 8 Plotly charts |
| **9** ✅ | `veris.notifications` — 4 channels, 5 alert policies, `DriftEngine`, dedup + digests |
| **10** ✅ | `veris.pipeline` — CI/CD orchestration, `SCMProvider` (GitHub), 4 GitHub Actions workflows |
| **11** ✅ | `veris.api` — versioned FastAPI REST layer, auth, DI, middleware, OpenAPI docs |
| **12** ✅ | Production deployment — Docker Compose (6 services), background jobs, cache, CLI, observability |
| **13** ✅ | **Veris Studio** — Next.js 15 frontend: dashboard, run explorer, regression viewer, ⌘K palette, Demo Mode |

Every phase is strictly additive — nothing in Phases 1–12 changed to gain
the frontend in Phase 13, and nothing in Phases 1–10 changed to gain the
REST API in Phase 11. See [Overall architecture](docs/architecture/overall-architecture.md)
for exactly why that's true.

---

## 🤝 Contributing

Veris was built under a strict clean-architecture discipline — every
public function is typed, documented, logged, and tested; every engine
depends on a port, never a concrete adapter. Keep that shape:

```bash
uv sync
uv run pre-commit install   # trailing-whitespace, ruff, black, mypy on every commit
make check                  # lint + typecheck + test before opening a PR
```

- **Adding a provider, metric, rule, baseline strategy, or notification
  channel?** Every one of those is a self-registering plugin — check the
  relevant `docs/architecture/*.md` for the exact port to implement; you
  should never need to modify the engine that consumes it.
- **Frontend changes** run through `npm run lint && npm run type-check &&
  npm run test && npm run build` from `frontend/` before a PR.
- Open an [issue](https://github.com/ayushsingh199/Veris/issues) or a
  pull request — `.github/workflows/ci.yml` runs lint + tests
  automatically on every PR to `main`.

<div align="center">
<br />

**[⬆ back to top](#veris)**

</div>
