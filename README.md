# Veris — Model Regression Detection System

A production-quality **Model Regression Detection System**.

> **Status:** Phase 13 — Veris Studio, the product frontend.
> Phase 1 laid down project infrastructure; Phase 2 added versioned prompt
> storage; Phase 3 added an LLM abstraction and `CustomerSupportClassifier`;
> Phase 4 added a provider registry/factory and a hand-curated golden
> dataset; Phase 5 added a task-agnostic `EvaluationRunner` with a
> pluggable metric system and artifact persistence; Phase 6 added run
> history, pluggable baseline selection, a diff engine, pluggable
> regression rules, and severity scoring; Phase 7 added `RunStore` — a
> backend-agnostic persistence port — and `SQLiteRunStore`, its first
> concrete backend; Phase 8 added `veris.reporting`, turning an evaluation
> run into a standalone HTML/JSON/Markdown report; Phase 9 added
> `veris.notifications` — a provider-agnostic alerting platform, a
> `DriftEngine`, five pluggable `AlertPolicy` implementations, and
> cooldown/rate-limit deduplication plus digest summaries; Phase 10 added
> `veris.pipeline` — orchestrating evaluation, regression, storage,
> reporting, and notifications into one CI/CD run, reporting outcomes back
> to GitHub via a pluggable `SCMProvider`; Phase 11 added `veris.api` — a
> versioned FastAPI REST layer exposing every prior phase through HTTP,
> with its own auth, DI, middleware, and OpenAPI documentation; Phase 12
> adds production deployment and operations: strongly-typed runtime
> profiles (`veris.profiles`), a full Docker Compose topology (nginx,
> Redis, Prometheus, Grafana, persistent volumes, health checks, graceful
> shutdown), a backend-agnostic background job system (`veris.jobs`), a
> `Cache` abstraction (`veris.cache`), expanded observability
> (`veris.observability`: tracing hooks, runtime diagnostics), release
> metadata (`veris.release`), and a polished `veris` CLI
> (`veris.cli`: serve/evaluate/report/migrate/config/worker/version/doctor);
> Phase 13 adds **Veris Studio** (`frontend/`) — a Next.js 15 product
> experience for everything Phases 1-12 built: a landing page, an
> executive dashboard, a GitHub-Actions-style run explorer, a flagship
> regression viewer with side-by-side output diffing, prompt/dataset
> browsers, report preview, a notification center, settings, and a
> Raycast-style ⌘K command palette — plus two small, justified REST
> additions (`GET /api/v1/prompts`, `GET /api/v1/datasets`,
> `GET /api/v1/runs/{run_id}/predictions`) so those pages have real data
> instead of placeholders. Nothing in Phases 1-12 changed to gain any of
> this — every new package (and the frontend itself) composes what
> already existed.

## Requirements

- Python 3.11
- [uv](https://docs.astral.sh/uv/) for dependency and environment management
- Docker + Docker Compose (optional, for containerized runs)

## Getting started

```bash
# Install Python 3.11 and sync dependencies into a local .venv
uv python install 3.11
uv sync

# Copy environment defaults and adjust as needed
cp .env.example .env
```

## Development workflow

All common tasks are available via the `Makefile`:

```bash
make install     # Install dependencies
make lint        # Ruff + Black (check mode)
make format      # Ruff + Black (auto-fix)
make typecheck   # mypy static analysis
make test        # pytest with coverage
make check       # lint + typecheck + test
```

Enable pre-commit hooks once, after `make install`:

```bash
uv run pre-commit install
```

## Configuration

Runtime configuration is environment-variable driven, defined in
[`src/veris/config.py`](src/veris/config.py) via `pydantic-settings`. All
variables use the `VERIS_` prefix. See [`.env.example`](.env.example) for
the full list of supported variables.

### Runtime profiles

`VERIS_ENVIRONMENT` selects one of five runtime profiles: `development`,
`testing`, `staging`, `production`, `demo`. [`src/veris/profiles.py`](src/veris/profiles.py)
is the single place that says what each profile suggests to
environment-aware subsystems (today: log level/format and the default
`Cache` backend) via `get_profile_defaults()`. A profile's suggestion is
purely advisory — every subsystem's own environment variable still wins
when set explicitly, and no `Settings` field's own default changes based
on the active profile. `development`/`testing`/`demo` default to an
in-memory cache with verbose console logging; `staging`/`production`
default to a shared Redis cache with structured JSON logging.

## Logging

Logging is configured centrally in
[`src/veris/logging_config.py`](src/veris/logging_config.py).
Call `configure_logging()` once at process start-up. Output format
(`console` or `json`) and level are controlled via `VERIS_LOG_FORMAT` and
`VERIS_LOG_LEVEL`.

## Project structure

```
.
├── prompts/                     # Versioned prompt YAML files (data)
│   ├── v1.yaml
│   └── v2.yaml
├── golden_dataset/               # Versioned golden dataset JSON files (data)
│   └── v1.json                     # ~100 hand-authored email records
├── artifacts/                     # Evaluation run output (git-ignored, created at runtime)
│   └── <run_id>/                     # predictions.json, metrics.json, summary.json, metadata.json, logs.txt
├── src/veris/                    # Application package
│   ├── config.py                   # Environment-driven settings
│   ├── logging_config.py           # Logging setup
│   ├── prompts/                     # Prompt versioning system (code)
│   │   ├── models.py                  # PromptConfig, FewShotExample
│   │   ├── exceptions.py              # Domain error hierarchy
│   │   ├── repository.py              # PromptRepository interface (port)
│   │   ├── yaml_repository.py         # YamlPromptRepository (adapter)
│   │   ├── validator.py               # PromptValidator (cross-file checks)
│   │   └── loader.py                   # PromptLoader (caching, DI, logging)
│   ├── golden_dataset/               # Golden dataset system (code)
│   │   ├── models.py                    # EmailRecord
│   │   ├── exceptions.py                # Domain error hierarchy
│   │   ├── repository.py                # GoldenDatasetRepository interface (port)
│   │   ├── json_repository.py           # JsonGoldenDatasetRepository (adapter)
│   │   ├── validator.py                 # GoldenDatasetValidator (cross-record checks)
│   │   ├── statistics.py                 # compute_statistics(), health score
│   │   └── loader.py                      # GoldenDatasetLoader (cache, filter, sample)
│   ├── llm/                          # LLM abstraction + email classifier
│   │   ├── base.py                     # LLMClient interface (port), CompletionRequest/Response
│   │   ├── registry.py                  # Provider name -> LLMClient class registry
│   │   ├── factory.py                    # LLMFactory (the only way to construct a provider)
│   │   ├── providers/                     # Provider implementations (self-registering)
│   │   │   ├── openai.py                    # OpenAIProvider (only file importing `openai`)
│   │   │   ├── mock.py                        # MockProvider (deterministic, zero deps)
│   │   │   └── anthropic.py                    # AnthropicProvider (registered scaffold)
│   │   ├── models.py                   # EmailInput, ClassificationResult, ClassificationSchema
│   │   ├── exceptions.py               # ProviderError, LLMTimeoutError, RetryLimitExceeded, ...
│   │   ├── config.py                    # LLMSettings (provider, model, retries, pricing, ...)
│   │   ├── pricing.py                    # ModelPricing, calculate_cost()
│   │   ├── tokenizer.py                   # Pre-flight token estimation (no external calls)
│   │   ├── retry.py                        # RetryPolicy (exponential backoff)
│   │   └── classifier.py                     # CustomerSupportClassifier (application service)
│   └── evaluation/                   # Generic evaluation engine (code)
│       ├── models.py                    # EvaluationTask, PredictionRecord
│       ├── results.py                    # MetricResult, EvaluationSummary, EvaluationResult, ArtifactManifest
│       ├── exceptions.py                 # Domain error hierarchy
│       ├── task_handler.py                # TaskHandler interface (port) — makes the engine task-agnostic
│       ├── task_registry.py                # Task name -> TaskHandler registry
│       ├── tasks/
│       │   └── email_classification.py       # EmailClassificationTaskHandler (only task-specific file)
│       ├── metrics/                        # Pluggable metric system
│       │   ├── base.py                        # Metric interface (port)
│       │   ├── registry.py                     # Metric name -> Metric class registry
│       │   └── {accuracy,category_accuracy,latency,token_usage,cost,summary_judge}.py
│       ├── execution.py                      # PredictionExecutor (concurrency, batching, cancellation)
│       ├── artifacts.py                       # ArtifactRepository (port)
│       ├── filesystem_artifacts.py             # FileSystemArtifactRepository (adapter)
│       ├── repository.py                       # RunRepository, EvaluationRepository (ports; SQLite adapters in veris.storage)
│       └── runner.py                             # EvaluationRunner (orchestrates all of the above)
│   └── regression/                   # Regression analysis engine (code)
│       ├── models.py                    # RunMetadata, RunHistory, BaselineReference
│       ├── results.py                    # MetricDelta, PredictionDelta, RunComparison
│       ├── reports.py                     # RuleResult, RegressionSummary, RegressionResult, ComparisonManifest
│       ├── exceptions.py                   # Domain error hierarchy
│       ├── severity.py                      # Extensible severity rank registry (PASS/WARNING/CRITICAL)
│       ├── repository.py                     # RunHistoryRepository, ComparisonRepository (ports; SQLite adapters in veris.storage)
│       ├── history.py                          # ArtifactRunHistoryRepository (adapter, built on ArtifactRepository)
│       ├── diff.py                              # DiffEngine — pure comparison of two EvaluationResults
│       ├── baseline/                            # Pluggable baseline-selection strategies
│       │   ├── base.py                            # BaselineStrategy interface (port)
│       │   └── {previous_run,latest_successful,named,best_accuracy,specific_run}.py
│       ├── rules/                                # Pluggable regression rules
│       │   ├── base.py                            # RegressionRule interface, ThresholdMetricRule base
│       │   ├── registry.py                         # Rule name -> RegressionRule class registry
│       │   └── {accuracy_drop,latency_increase,cost_increase,summary_score_drop,token_spike}.py
│       └── engine.py                               # RegressionEngine (orchestrates all of the above)
│   └── storage/                      # Persistent storage: RunStore + SQLite backend (code)
│       ├── run_store.py                 # RunStore interface (port) — the backend-agnostic contract
│       ├── config.py                     # StorageSettings (VERIS_STORAGE_ prefix)
│       ├── exceptions.py                 # Domain error hierarchy
│       ├── database.py                    # Database — engine, locked sessionmaker, schema creation
│       ├── orm/                             # SQLAlchemy 2.x declarative models (8 tables)
│       │   ├── base.py                        # Base, TZDateTime (UTC-safe datetime column type)
│       │   ├── runs.py                          # RunRow, TaskRow, MetricRow, PredictionRow, ArtifactRow, RunTagRow
│       │   └── comparisons.py                    # ComparisonRow, RuleResultRow
│       ├── mappers.py                        # ORM row -> Pydantic model conversions (runs)
│       ├── comparison_mappers.py              # ORM row -> Pydantic model conversions (comparisons)
│       ├── row_builders.py                    # Pydantic model -> unsaved ORM row conversions
│       ├── sqlite/                          # SQLiteRunStore, composed from single-purpose helpers
│       │   ├── writer.py                       # _RunWriter (transactional save/tag/delete)
│       │   ├── reader.py                        # _RunReader (single-run loads)
│       │   ├── queries.py                       # _RunQueries (list/filter/latest/best/baseline)
│       │   ├── comparisons.py                   # _ComparisonStore (comparison persistence/queries)
│       │   └── store.py                          # SQLiteRunStore (RunStore + ComparisonRepository facade)
│       ├── legacy_adapters.py                # SQLiteRunRepository, SQLiteEvaluationRepository, SQLiteRunHistoryRepository
│       └── exporters.py                      # export_run_to_json, export_run_to_csv
│   └── reporting/                    # HTML reporting and visualization (code)
│       ├── models.py                    # ReportRequest, ReportManifest, ReportFormat
│       ├── formatting.py                 # Shared display formatting (percent/ms/$/duration/badges)
│       ├── builder.py                     # ReportBuilder (orchestrates sections + charts)
│       ├── manifest.py                     # build_report_manifest()
│       ├── renderer.py                      # HtmlRenderer (Jinja2, inlines CSS/JS/Plotly.js)
│       ├── exceptions.py                     # Domain error hierarchy
│       ├── view_models/                        # Typed, pre-formatted models templates render
│       │   ├── badges.py                          # Badge
│       │   ├── sections.py                         # OverviewSection, MetricSection, ... (9 sections)
│       │   ├── charts.py                            # RenderedChart, ChartSection
│       │   └── report.py                            # ReportViewModel (top-level)
│       ├── sections/                            # 9 independent section builders (pure functions)
│       │   └── {overview,metrics,regression,rule_results,predictions,artifacts,run_metadata,timeline,storage_metadata}.py
│       ├── charts/                              # Plotly figure builders, independent of templates
│       │   ├── base.py                            # render_chart(), CHART_VERSIONS
│       │   ├── builder.py                          # build_chart_section() (orchestrates all 8)
│       │   ├── trends.py                            # accuracy/latency/cost/token_usage trends (shared helper)
│       │   ├── category_accuracy.py                  # Per-category accuracy breakdown
│       │   ├── regression_charts.py                   # Regression timeline + severity distribution
│       │   └── run_timeline.py                         # Run duration over time
│       ├── exporters/                           # Self-registering HTML/JSON/Markdown exporters
│       │   ├── registry.py                        # register_exporter(), export_report()
│       │   ├── html.py, json_export.py, markdown.py
│       ├── templates/                           # Jinja2 templates
│       │   ├── report.html                        # Base layout: nav, includes, footer
│       │   └── sections/*.html                      # One partial per section
│       └── static/                              # Inlined into the rendered document
│           ├── report.css                          # Cards, tables, badges, dark mode, diff highlighting
│           └── report.js                            # Dark-mode toggle, sticky-nav highlighting
│   └── notifications/                # Notification platform + drift detection (code)
│       ├── models.py                    # NotificationMessage, NotificationResult
│       ├── channel.py                    # NotificationChannel interface (port)
│       ├── dispatcher.py                  # NotificationDispatcher (fan-out, failure isolation)
│       ├── dedup.py                        # Deduplicator (cooldown, rate limit, suppression, grouping)
│       ├── digest.py                        # NotificationDigest model + build_digest()
│       ├── config.py                         # NotificationConfig (VERIS_NOTIFICATIONS_ prefix)
│       ├── exceptions.py                      # Domain error hierarchy
│       ├── evaluator.py                        # AlertEvaluator (failure-isolated, combine_severities)
│       ├── channels/                            # Self-contained NotificationChannel implementations
│       │   ├── _http.py                            # Shared POST helper (Slack + Webhook)
│       │   └── {console,mock,slack,webhook}.py
│       ├── drift/                                # Windowed trend / gradual degradation detection
│       │   ├── models.py                            # DriftResult
│       │   └── engine.py                             # DriftEngine
│       ├── policies/                             # 5 pluggable AlertPolicy implementations
│       │   ├── base.py                             # AlertPolicy, AlertContext, AlertDecision, AbsoluteMetricThresholdPolicy
│       │   └── {regression,severity,latency,cost,drift}.py
│       └── templates/                            # Presentation-independent notification templates
│           ├── base.py                             # NotificationTemplate interface (port)
│           └── {evaluation_completed,regression,drift_warning,system_error,daily_summary}.py
│   └── pipeline/                     # CI/CD integration and SCM platform (code)
│       ├── models.py                    # PipelineStatus, ExitCode, PipelineContext, StepResult, PipelineResult
│       ├── exceptions.py                 # Domain error hierarchy
│       ├── step.py                        # PipelineStep interface (port)
│       ├── pipeline.py                     # Pipeline (generic orchestrator, partial failure recovery)
│       ├── merge_policy.py                  # MergePolicy, MergeDecision
│       ├── evaluation_pipeline.py            # EvaluationPipeline (Pipeline + MergePolicy composition)
│       ├── config.py                          # PipelineConfig + Trigger/Threshold/BranchRule/ArtifactRetention/NotificationBehavior/Caching configs
│       ├── markdown.py                         # render_pr_comment() — the one place GitHub-flavored Markdown is hardcoded
│       ├── drift_check.py                       # CLI: scheduled drift detection (composes Phase 9's DriftEngine)
│       ├── __main__.py                           # CLI: python -m veris.pipeline — runs the pipeline, reports to SCM
│       ├── steps/                                # 7 independent, independently testable pipeline steps
│       │   └── {load_prompt,load_dataset,evaluation,regression,persistence,reporting,notification}.py
│       └── scm/                                  # SCM (source control management) abstraction
│           ├── models.py                            # CommitState, CheckConclusion, SCMOperationResult
│           ├── provider.py                           # SCMProvider interface (port)
│           ├── github.py                              # GitHubProvider (httpx-based REST client)
│           ├── mock.py                                 # MockSCMProvider (in-memory test double)
│           └── _http.py                                # Shared HTTP request helper
│   └── api/                          # FastAPI service layer and REST API (code)
│       ├── app.py                        # create_app() — the only place FastAPI is wired up
│       ├── config.py                      # APISettings (VERIS_API_ prefix)
│       ├── metrics.py                      # Prometheus metric bundle, bound to a per-app registry
│       ├── routers/                          # HTTP layer — typed request/response models only
│       │   ├── metrics.py                       # GET /metrics (unversioned, unauthenticated)
│       │   └── v1/                               # /api/v1/{health,runs,evaluations,regressions,reports,notifications,pipeline,config}
│       ├── services/                          # Application services — compose existing engines
│       │   └── {health,run,evaluation,regression,report,notification,pipeline,config}_service.py
│       ├── schemas/                            # Dedicated API contract models (never internal domain models)
│       │   └── {common,health,runs,evaluations,regressions,reports,notifications,pipeline,config}.py
│       ├── dependencies/                        # FastAPI DI providers, reading from app.state
│       ├── auth/                                  # Authenticator port + NoOp/APIKey implementations
│       ├── middleware/                              # RequestID, Observability, SecurityHeaders
│       └── exceptions/                                # Typed APIError hierarchy + registered handlers
│   ├── profiles.py                     # Runtime profile defaults (Phase 12 Part A)
│   ├── release.py                       # ReleaseInfo: version, git SHA, build timestamp, schema (Part G)
│   ├── cache/                             # Cache abstraction (Part E)
│   │   ├── cache.py                          # Cache interface (port)
│   │   ├── memory.py                          # MemoryCache
│   │   ├── redis_cache.py                      # RedisCache
│   │   └── config.py                            # CacheSettings (VERIS_CACHE_ prefix)
│   ├── jobs/                              # Background job system (Part C)
│   │   ├── models.py                         # Job, JobStatus
│   │   ├── queue.py                           # JobQueue interface (port)
│   │   ├── memory_queue.py                     # InMemoryJobQueue
│   │   ├── runner.py                            # JobRunner — handler registry + dispatch
│   │   ├── worker.py                             # Worker — dequeue/execute loop, graceful stop
│   │   └── handlers/                              # evaluation/reporting/notification/drift jobs
│   ├── observability/                     # Tracing hooks + runtime diagnostics (Part D)
│   │   ├── tracing.py                        # Tracer interface (port) + LoggingTracer
│   │   └── diagnostics.py                     # run_diagnostics() — backs `veris doctor`
│   └── cli/                               # The `veris` console script (Part F)
│       └── {serve,evaluate,report,migrate,config,worker,version,doctor}.py
├── docs/architecture/             # Mermaid architecture diagrams (GitHub-rendered)
├── deploy/                       # Deployment assets composed by docker-compose.yml (Phase 12 Part B)
│   ├── nginx/nginx.conf              # Reverse proxy in front of the app service
│   ├── prometheus/prometheus.yml      # Scrape config targeting app:8000/metrics
│   └── grafana/provisioning/           # Auto-provisioned Prometheus datasource
├── frontend/                     # Veris Studio — Next.js 15 product frontend (Phase 13)
│   └── src/{app,components,hooks,services,lib,providers,types,styles}/
├── scripts/
│   └── seed_demo_data.py          # Generates demo/veris.db + demo/reports/ (mock provider)
├── demo/                          # Bundled Demo Mode data (committed; see `make demo-seed`)
│   ├── veris.db                      # Pre-seeded SQLite database
│   └── reports/                        # Pre-rendered HTML reports
├── tests/                        # Test suite (mirrors src/ layout)
├── .github/workflows/             # GitHub Actions
│   ├── ci.yml                        # Lint + test CI pipeline
│   ├── evaluate.yml                   # Evaluates PRs, comments, sets status/checks
│   ├── report.yml                      # Regenerates the HTML report after a merge
│   ├── nightly.yml                      # Scheduled regression monitoring + drift detection
│   └── release.yml                       # Stricter evaluation gate for tagged releases
├── Dockerfile                     # Multi-stage, uv-based image; runs `veris serve`
├── docker-compose.yml             # app, worker, redis, nginx, prometheus, grafana
├── pyproject.toml                 # Dependencies + tool configuration
└── Makefile                       # Common developer commands
```

## Prompt versioning

Prompts are versioned configuration, not code — each revision of a system
prompt (model, sampling params, few-shot examples) lives in its own YAML
file so it can be inspected, diffed, and loaded independently.

### Architecture

The system follows clean architecture: an abstract `PromptRepository`
"port" decouples prompt storage from everything that consumes prompts.
Today's only adapter is YAML-file-backed; a future database-backed
repository would implement the same interface without changing
`PromptLoader` or any calling code.

```
PromptLoader  →  PromptRepository (interface)  ←  YamlPromptRepository
   (cache,           (get / get_latest /              (reads prompts/*.yaml,
    logging,          list_versions)                    delegates cross-file
    DI)                                                  checks to PromptValidator)
```

| Component | Responsibility |
|---|---|
| `PromptConfig` / `FewShotExample` | Pydantic models; enforce per-field validation (version format, temperature range, non-blank text, timezone-aware timestamps). |
| `PromptRepository` | Abstract interface (`get`, `get_latest`, `list_versions`) that storage adapters implement. |
| `YamlPromptRepository` | Concrete adapter that reads and parses `*.yaml` / `*.yml` files from a directory. |
| `PromptValidator` | Cross-file checks that a single `PromptConfig` can't express on its own: duplicate versions, filename/version mismatches. |
| `PromptLoader` | Application-facing service. Takes a `PromptRepository` via constructor injection, adds an in-memory cache, and logs every load. |

### How prompts are stored

Each prompt version is one YAML file under [`prompts/`](prompts/), named
after its version (`v1.yaml`, `v2.yaml`, ...). Required fields:

```yaml
version: v2                       # must match ^v[0-9]+$ and the filename
created_at: "2026-03-02T14:30:00Z"  # must include a UTC offset
description: "What changed in this revision."
model_name: gpt-4o
temperature: 0.1                  # 0.0 – 2.0
max_tokens: 32                    # 1 – 128000
system_prompt: |
  You are ...
few_shot_examples:                # optional, defaults to []
  - input: "..."
    output: "..."
```

### Creating a new version

1. Copy the highest existing file, e.g. `prompts/v2.yaml` → `prompts/v3.yaml`.
2. Set `version: v3` (must equal the filename stem) and a fresh `created_at`.
3. Update whatever changed — `system_prompt`, `model_name`, `temperature`,
   `max_tokens`, or `few_shot_examples`.
4. Run `make test` — validation and cross-file checks (duplicate versions,
   filename/version mismatches) run as part of the test suite and will
   fail loudly on a malformed file.

Never edit an existing version file in place; each version is immutable
history. Add a new one instead.

### How PromptLoader works

```python
from veris.prompts import create_default_prompt_loader

loader = create_default_prompt_loader()  # reads from ./prompts by default

loader.load("v2")        # exact version, cached after first load
loader.load_latest()     # highest created_at, cached after first load
loader.list_versions()   # ['v1', 'v2'], always re-reads (not cached)
```

`PromptLoader` depends only on the abstract `PromptRepository`, not on
`YamlPromptRepository` directly — swap in a different adapter (e.g. a
database-backed repository) by constructing `PromptLoader(my_repository)`
instead of using the default factory. Every load is logged (an `INFO` line
on cache miss, `DEBUG` on cache hit); failures are logged and re-raised
with the specific exception type (`PromptNotFoundError`,
`PromptParsingError`, `PromptValidationError`, `DuplicateVersionError`).

### How validation works

Validation happens in two layers:

1. **Per-field (`PromptConfig`, via Pydantic):** required fields, `version`
   must match `vN`, `created_at` must be timezone-aware, `temperature`
   must be in `[0.0, 2.0]`, `max_tokens` must be a positive integer up to
   128,000, and text fields (`description`, `model_name`, `system_prompt`,
   few-shot `input`/`output`) must not be blank.
2. **Cross-file (`PromptValidator`), applied by `YamlPromptRepository`:**
   the filename stem must equal the file's own `version` field, and no two
   files may declare the same `version`.

Malformed YAML and files that aren't a YAML mapping raise
`PromptParsingError`; a missing directory or unknown version raises
`PromptNotFoundError`.

## LLM layer and email classifier

`src/veris/llm/` is a provider-agnostic LLM abstraction with one concrete
use case built on top of it: `CustomerSupportClassifier`. The abstraction
is deliberately reusable — nothing in `base.py`, `retry.py`, `pricing.py`,
or `tokenizer.py` knows what "email classification" is, and nothing
outside `providers/` knows which LLM vendor is in use.

### Why the abstraction layer exists

Every piece of business logic (`classifier.py`, and any future evaluation
task) depends on the abstract `LLMClient` interface, never on a specific
provider SDK, and never constructs a provider directly — always through
`LLMFactory`. This buys three things:

1. **Testability** — the default provider is `MockProvider`; the entire
   test suite (and local development, by default) runs with zero network
   access, zero SDK calls, and no API key.
2. **Swappability** — a new provider is a new file in `providers/` plus one
   line of self-registration; `registry.py`, `factory.py`, and
   `classifier.py` never change.
3. **Reuse** — a future evaluation harness, golden-dataset runner, or other
   LLM-backed feature calls `LLMClient.complete()` with its own
   `response_schema`; it does not need its own retry/timeout/cost logic.

### Provider architecture

```
CustomerSupportClassifier  →  LLMFactory  →  registry.get_provider_class(name)  →  LLMClient (interface)
        │                          │                                                      ▲
        │                          └── settings.provider ('mock' by default)              │
        └── never imports a provider directly ───────────────────────────────────────┘
                                                                          providers/openai.py, mock.py, anthropic.py
                                                                          (each self-registers on import)
```

| Component | Responsibility |
|---|---|
| `LLMClient` | Abstract port: `from_settings(settings)` + `async complete(request) -> response`. The only thing application code depends on. |
| `CompletionRequest` / `CompletionResponse` | Provider-agnostic frozen dataclasses (internal transfer objects, not validated external input). |
| `registry.py` | Maps provider name → `LLMClient` subclass. Providers call `register_provider(name, cls)` at import time — the registry itself never lists providers by name. |
| `LLMFactory` | `factory.create(name=None)` resolves the provider name from `LLMSettings.provider` (or an override), looks it up in the registry, and calls `provider_cls.from_settings(settings)`. The **only** place allowed to construct a provider. |
| `providers/openai.py` — `OpenAIProvider` | Uses the OpenAI SDK's structured-output API (`chat.completions.parse`). Translates every raw SDK exception into a typed one. The only file that imports `openai`. |
| `providers/mock.py` — `MockProvider` | Deterministic: hashes the request to fill any Pydantic `response_schema` with valid, reproducible values. No network, no dependency, no API key. Default provider (`LLMSettings.provider == "mock"`). |
| `providers/anthropic.py` — `AnthropicProvider` | A complete, registered, type-checked `LLMClient` — `from_settings()` works today. `complete()` raises `NotImplementedError` with a docstring specifying exactly what a real implementation needs. |
| `RetryPolicy` | Generic exponential-backoff retry, injected with a provider-specific allowlist of retryable exception types. Doesn't know what "OpenAI" or "timeout" means. |
| `ModelPricing` / `calculate_cost()` | Pure cost function; prices always come from `LLMSettings`, never hardcoded in client/classifier code. |
| `ApproximateTokenizer` | Dependency-free, pre-flight token estimate (logging only) — real token counts always come from the provider's `usage` response. |
| `CustomerSupportClassifier` | The only component that knows about email classification. Composes `LLMClient` + `PromptLoader` via constructor injection. |

### The mock provider

```python
from veris.llm import LLMFactory
from veris.llm.config import LLMSettings

client = LLMFactory(LLMSettings(provider="mock")).create()
```

Given the same `CompletionRequest`, `MockProvider` always returns the same
parsed result — it derives every field of `request.response_schema`
deterministically from a hash of the user prompt (handles `str`, `int`,
`float`, `bool`, and string `Literal` fields generically, so it works for
`ClassificationSchema` today and any future schema without changes). This
is why `LLMSettings.provider` defaults to `"mock"`: `create_default_classifier()`
works out of the box with no API key, and it's what every test in this
repository actually calls.

### How to swap providers

Add a new file implementing `LLMClient`:

```python
# src/veris/llm/providers/my_provider.py
class MyProvider(LLMClient):
    @classmethod
    def from_settings(cls, settings: LLMSettings) -> "MyProvider":
        ...
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        ...  # translate request -> vendor SDK call, map exceptions, return CompletionResponse

register_provider("my-provider", MyProvider)
```

Import it from `providers/__init__.py`, then use it with
`VERIS_LLM_PROVIDER=my-provider` or `LLMFactory().create("my-provider")`.
Nothing in `classifier.py`, `factory.py`, `registry.py`, or any test that
targets `LLMClient` needs to change.

### How prompts flow into inference

1. `CustomerSupportClassifier` loads a `PromptConfig` via the Phase 2
   `PromptLoader` — either a pinned `prompt_version` or the latest.
2. It builds the user-turn prompt by formatting the prompt's
   `few_shot_examples` followed by the target email, and takes `model_name`,
   `temperature`, and `max_tokens` directly from that same `PromptConfig` —
   these are versioned alongside the prompt, not set separately.
3. It sends a `CompletionRequest` with `response_schema=ClassificationSchema`
   (the thin `category` + `summary` shape the LLM must produce) to `LLMClient`.
4. The `CompletionResponse` (parsed result + real token usage + latency) is
   enriched with provenance (`model_name`, `prompt_version`) and cost into
   the final `ClassificationResult`.

### Configuration

`LLMSettings` (`src/veris/llm/config.py`) reads `VERIS_LLM_`-prefixed env
vars: `PROVIDER` (`mock` by default; also `openai`, `anthropic`),
`MODEL_NAME`, `TEMPERATURE`, `MAX_TOKENS`, `TIMEOUT_SECONDS`,
`MAX_RETRIES`, `BASE_BACKOFF_SECONDS`, `PROMPT_VERSION` (unset = latest),
`PRICING_INPUT_PER_1K`, `PRICING_OUTPUT_PER_1K`. The OpenAI API key itself
is read from the SDK's own `OPENAI_API_KEY` environment variable, not a
`VERIS_LLM_` var, since it's a third-party credential rather than
application config. `PROVIDER` is deliberately a plain string, not a
closed enum — the provider registry, not `LLMSettings`, is the source of
truth for which names are valid, so adding a provider never requires a
change here.

### Error handling

`ProviderError`, `LLMTimeoutError`, `RetryLimitExceeded`, and
`InvalidLLMResponse` (`src/veris/llm/exceptions.py`) are the only
exceptions that cross the `LLMClient` boundary — raw `openai.*` exceptions
never do. Timeouts, rate limits, connection errors, and 5xx responses are
retried with exponential backoff; everything else (bad requests, auth
failures, and any response that fails schema validation) fails immediately
without retrying.

## Golden dataset

`src/veris/golden_dataset/` is a hand-curated set of ground-truth customer
support emails, intended for future evaluation/regression-detection work.
It deliberately mirrors `veris.prompts`' architecture — same port/adapter
split, same validator pattern, same DI'd loader — since it's solving the
same kind of problem (a versioned, validated collection of records) a
second time in this codebase.

### How the dataset is stored

Each dataset version is one JSON file under
[`golden_dataset/`](golden_dataset/), named after its version (`v1.json`,
...) — a JSON array where every record also declares its own
`dataset_version`, which must match the filename (checked by
`GoldenDatasetValidator`, exactly like prompt files). Required fields:

```json
{
  "id": "email-001",
  "email": "The raw customer support email text.",
  "expected_category": "billing",
  "expected_summary": "One-line ground-truth summary.",
  "difficulty": "easy",
  "notes": "Optional curator notes, e.g. why this is an edge case.",
  "tags": ["duplicate-charge"],
  "created_at": "2026-01-05T09:12:00Z",
  "dataset_version": "v1"
}
```

`golden_dataset/v1.json` contains 100 records, hand-authored (not
LLM-generated) directly as static file content: 25 each across `billing`,
`technical`, `account`, and `general`, spanning `easy`/`medium`/`hard`
difficulty, and covering every required edge case via tags — `short`,
`long`, `mixed-language`, `typo`, `emoji`, `sarcasm`, `ambiguous`,
`multi-issue`.

### Dataset lifecycle

1. Copy the highest existing file, e.g. `golden_dataset/v1.json` →
   `golden_dataset/v2.json`.
2. Add, edit, or remove records. Every record's `dataset_version` must
   equal `"v2"` (matching the new filename) and every `id` must stay
   unique across the file.
3. Run `make test` — schema validation, duplicate-id detection, and
   filename/version consistency all run as part of the test suite.
4. Never edit `v1.json` in place once it's in use as a baseline — add a
   new version instead, exactly like prompts.

### GoldenDatasetLoader

```python
from veris.golden_dataset import create_default_dataset_loader

loader = create_default_dataset_loader()  # reads from ./golden_dataset by default

loader.load_all()                          # every record, cached after first load
loader.get_by_id("email-001")              # single record, cached per id
loader.filter_by_tag("sarcasm")            # records carrying a given tag
loader.filter_by_difficulty("hard")        # records at a given difficulty
loader.sample(10, seed=42)                 # reproducible random sample
loader.statistics()                        # DatasetStatistics snapshot
```

Like `PromptLoader`, it depends only on the abstract `GoldenDatasetRepository`
— swapping `JsonGoldenDatasetRepository` for a future database-backed
repository means writing a new adapter, not touching the loader or any
code that calls it.

### Statistics and health score

`compute_statistics()` (`statistics.py`) is a pure function over a list of
`EmailRecord`s — it does **not** assume the input already passed
validation, so it independently re-detects duplicate ids rather than
trusting the caller. It reports category/difficulty/tag distributions,
duplicate ids, and a count of records with blank `notes`, then combines
duplicates and missing notes into a single `health_score` in `[0.0, 1.0]`
(1.0 = no defects; duplicates are weighted more heavily than missing notes,
since missing notes on a straightforward record is normal, not a defect).

### Validation

Two layers, same shape as prompts:

1. **Per-record (`EmailRecord`, via Pydantic):** required fields,
   `expected_category` must be one of the four supported categories,
   `difficulty` must be `easy`/`medium`/`hard`, `email` and
   `expected_summary` must not be blank, `created_at` must be
   timezone-aware, `dataset_version` must match `vN`, and `tags` must be
   non-blank and unique within a record.
2. **Cross-record (`GoldenDatasetValidator`), applied by
   `JsonGoldenDatasetRepository`:** no two records anywhere in the dataset
   may share an `id`, and every record in a file must declare the
   `dataset_version` implied by that file's name.

Malformed JSON and files that aren't a JSON array raise
`DatasetParsingError`; a missing directory or unknown id raises
`DatasetNotFoundError`; duplicate ids raise `DuplicateRecordError`.

## Evaluation engine

`src/veris/evaluation/` runs any registered evaluation task against its
dataset, scores it with pluggable metrics, and writes the result to disk —
without ever importing anything specific to email classification. It's the
same clean-architecture discipline as `prompts/` and `golden_dataset/`,
applied one layer up: prompts and datasets are *versioned data*; this is
the *orchestration* that consumes them.

### Why the engine is task-agnostic, not just in theory

`EvaluationRunner`, every `Metric`, and the result models (`PredictionRecord`,
`MetricResult`, ...) only ever touch plain `dict[str, Any]` for a
prediction's input/expected/actual fields — never a concrete type like
`EmailRecord` or `ClassificationSchema`. The one place task-specific
knowledge is allowed to exist is behind the `TaskHandler` port:

```
EvaluationRunner  →  TaskHandler (interface)  ←  EmailClassificationTaskHandler
   (loads task,         (load_dataset,               (only file in the engine
    prompt, provider;    record_id,                    that imports EmailRecord,
    delegates dataset     expected_output,               ClassificationSchema,
    + request-building     build_request)                 or golden_dataset)
    to the handler)
```

This mirrors the provider registry from Phase 4 exactly: `TaskHandler`
implementations self-register into `task_registry.py` by name, so a future
`SqlGenerationTaskHandler` or `RagTaskHandler` is a new file plus one
`register_task_handler()` call — `runner.py`, every `Metric`, and the
result models never change. As proof, `tests/evaluation/` exercises the
runner and executor almost entirely through `FakeTaskHandler`, a test
double with a schema that has nothing to do with email — only one test
(`test_run_with_real_email_classification_task`) touches the real task.

### EvaluationTask

```python
from veris.evaluation import EvaluationTask

task = EvaluationTask(
    task_name="email_classification",  # registered TaskHandler name
    description="Baseline v2 prompt against gpt-4o-mini",
    prompt_version=None,     # None = latest; or pin e.g. "v2"
    dataset_version=None,    # None = all records; or pin e.g. "v1"
    provider="mock",         # registered LLMFactory provider name
    model="gpt-4o-mini",     # model under test — independent of the prompt's own model_name
    metrics=["accuracy", "category_accuracy", "latency", "cost"],
    configuration={},        # free-form, e.g. {"judge_model": "gpt-4o"} for summary_judge
)
```

`model` is deliberately separate from the prompt's `model_name` — the
prompt supplies `temperature`/`max_tokens`/few-shot examples (what's being
tuned), while `EvaluationTask.model` says which model this run is testing,
so the same prompt can be evaluated against multiple models without
editing the prompt file.

### EvaluationRunner

```python
from veris.evaluation import EvaluationRunner

runner = EvaluationRunner()  # defaults: LLMFactory(), default PromptLoader, FileSystemArtifactRepository()
result = await runner.run(task, concurrency=5, batch_size=20)

result.summary.total_records          # dataset size processed
result.summary.successful_predictions
result.summary.metrics                # list[MetricResult]
```

`run()` does, in order: resolve the `TaskHandler` from `task.task_name`;
load the prompt (pinned version or latest); load the dataset via the
handler; build the LLM provider via `LLMFactory(...).create(task.provider)`;
execute predictions through `PredictionExecutor`; compute every metric in
`task.metrics`; write artifacts. Setup failures (unknown task, missing
prompt, missing dataset, unregistered provider) raise immediately and
loudly — there's no partial result to salvage. Per-record prediction
failures and per-metric failures do **not** abort the run: a broken
record becomes a `PredictionRecord` with `error` set, and a broken/misspelled
metric is logged and skipped, so one problem never costs you the whole run.

`PredictionExecutor` (used internally, independently testable) owns
concurrency and batching: `concurrency` bounds in-flight LLM calls via an
`asyncio.Semaphore`; `batch_size` chunks the dataset so `asyncio.gather` is
never handed the whole dataset at once. An optional `cancellation_event`
is checked between batches — set it externally and the run stops early,
still returning and persisting whatever predictions completed. A genuine
`asyncio.CancelledError` (e.g. the run's own task being cancelled) is
logged and re-raised, never swallowed.

### Metric plugins

```python
from veris.evaluation.metrics.base import Metric
from veris.evaluation.metrics.registry import register_metric

class MyMetric(Metric):
    name = "my_metric"
    async def evaluate(self, predictions, *, task):
        ...
        return MetricResult(metric_name=self.name, value=..., details={...})

register_metric("my_metric", MyMetric)
```

Every metric receives the same constructor shape (`Metric(llm_client=...)`)
so the runner can build any registered metric generically — most ignore
`llm_client`; `SummaryJudgeMetric` uses it to call the LLM as a judge,
reusing the exact client the run already built (so it runs against
`MockProvider` in every test, never a real API).

| Metric | What it measures |
|---|---|
| `AccuracyMetric` | Generic exact-match rate: every key in `expected_output` must equal `actual_output`. Works for any task with exactly-matchable outputs (SQL, labels, ...). |
| `CategoryAccuracyMetric` | Classification-specific: matches only the `category` key (ignores free-text fields like a summary), with a per-category breakdown. |
| `LatencyMetric` | Average/min/max/p95 request latency in milliseconds. |
| `TokenUsageMetric` | Total/average input, output, and total tokens. |
| `CostMetric` | Total/average estimated USD cost. |
| `SummaryJudgeMetric` | LLM-as-judge: scores predicted vs. expected summary similarity 0–10, normalized to `[0, 1]`, averaged across judged predictions. |

Adding a metric is exactly one new class plus one `register_metric()` call
— `runner.py` and every other metric are untouched.

### Artifacts

Every run writes `artifacts/<run_id>/`:

| File | Contents |
|---|---|
| `predictions.json` | Every `PredictionRecord` (input, expected/actual output, tokens, cost, latency, error). |
| `metrics.json` | Every `MetricResult`. |
| `summary.json` | The `EvaluationSummary` (counts, timing, metrics). |
| `metadata.json` | The `EvaluationTask` that was run. |
| `logs.txt` | Human-readable progress lines from the run. |
| `manifest.json` | An `ArtifactManifest` — run id, directory, and the logical name → filename map above. |

Writing goes through the `ArtifactRepository` port (`artifacts.py`);
`FileSystemArtifactRepository` is today's only implementation. A future
report generator should read these files back via the repository rather
than recomputing anything from `EvaluationResult` directly — the artifacts
*are* the source of truth for a completed run.

### Storage interfaces

`repository.py` defines `RunRepository` (run metadata/history) and
`EvaluationRepository` (full results, for cross-run comparison and
regression detection) as pure abstract interfaces — deliberately left
unbacked by any concrete storage in Phase 5. As of Phase 7 both have a
real implementation, `SQLiteRunRepository` and `SQLiteEvaluationRepository`
(see [Persistent storage](#persistent-storage-runstore-and-sqlite)); neither
required a single change to `runner.py`, `artifacts.py`, or these
interfaces themselves — exactly the point of defining the ports first.

### Adding a new evaluation task

1. Define a Pydantic `response_schema` for what the LLM must produce (like `ClassificationSchema`).
2. Implement `TaskHandler` in a new `tasks/my_task.py`: `load_dataset`,
   `record_id`, `expected_output`, `build_request`.
3. Call `register_task_handler("my_task", MyTaskHandler())` at the bottom of that file.
4. Import it from `tasks/__init__.py`.
5. Run it: `EvaluationTask(task_name="my_task", ..., metrics=["accuracy", "latency"])`.

No change to `runner.py`, `execution.py`, `artifacts.py`, or any existing metric.

## Regression detection engine

`src/veris/regression/` compares two evaluation runs — a *baseline* and a
*candidate* — and reports what changed. It is built entirely on top of the
artifacts Phase 5 already writes: it never re-runs a prediction, never
calls an LLM, and never recomputes a metric. Architecture diagrams for
this engine (and the rest of Veris) are in
[`docs/architecture/`](docs/architecture/), rendered as GitHub-native
Mermaid; [`regression-engine.md`](docs/architecture/regression-engine.md)
is the one to start with.

### Why the engine has no idea what email classification is

Exactly like `EvaluationRunner` in Phase 5, `RegressionEngine` only ever
touches `EvaluationResult`, `RunComparison`, and plain metric names/values
— never `EmailRecord` or `ClassificationSchema`. All task-specific
knowledge already lives behind Phase 5's `TaskHandler`; the regression
engine simply consumes whatever that produced. This means the exact same
`RegressionEngine`, baseline strategies, and rules work unmodified for any
future task (SQL generation, RAG, ...) the moment it has two runs on disk.

### Run history

```python
from veris.regression import ArtifactRunHistoryRepository
from veris.evaluation import FileSystemArtifactRepository

history = ArtifactRunHistoryRepository(FileSystemArtifactRepository())

history.get_run_metadata("run-abc123")      # -> RunMetadata
history.list_run_ids("email_classification") # -> chronological list[str]
history.get_latest_run("email_classification")
history.get_run_history("email_classification")  # -> RunHistory
history.label_run("run-abc123", "release-1.2")
history.get_run_by_label("email_classification", "release-1.2")
```

`ArtifactRunHistoryRepository` is a `RunHistoryRepository` (port, defined
in `repository.py`) built entirely on top of the existing
`ArtifactRepository` — it composes `load_task` / `load_summary` /
`list_runs` rather than reading the filesystem itself, so it works
against any current or future `ArtifactRepository` adapter unchanged.
Labels (used by `NamedBaselineStrategy`) are the one piece of new state it
owns: a small JSON sidecar file (`artifacts/_labels.json` by default),
kept separate from the immutable per-run artifacts Phase 5 writes.
`RunMetadata.is_fully_successful` (`failed_predictions == 0`) is what
`LatestSuccessfulRunStrategy` and default factory wiring use to skip
broken runs.

### Baseline strategies

```
RegressionEngine  →  BaselineStrategy (interface)  ←  PreviousRunStrategy
                                                    ←  LatestSuccessfulRunStrategy
                                                    ←  NamedBaselineStrategy
                                                    ←  BestAccuracyStrategy
                                                    ←  SpecificRunStrategy
```

| Strategy | Resolves the baseline to... |
|---|---|
| `PreviousRunStrategy` (default) | The run immediately before the candidate in chronological history. |
| `LatestSuccessfulRunStrategy` | The most recent run with zero failed predictions. |
| `NamedBaselineStrategy` | Whatever run currently carries a given label (e.g. `"release-1.2"`). |
| `BestAccuracyStrategy` | The historical run with the highest value for a given metric (default `accuracy`). |
| `SpecificRunStrategy` | One pinned `run_id`, validated against the candidate's `task_name`. |

Every strategy implements one method —
`resolve(*, task_name, candidate_run_id) -> BaselineReference` — and
raises `BaselineNotFoundError` if nothing qualifies (e.g. the candidate is
the first run ever, or a label doesn't exist). `RegressionEngine` depends
only on the abstract `BaselineStrategy`; a new strategy is a new class,
never a change to the engine. Add one by implementing the interface and
passing an instance to `RegressionEngine(baseline_strategy=...)`.

### RegressionEngine and the diff engine

```python
from veris.regression import create_default_regression_engine

engine = create_default_regression_engine()  # PreviousRunStrategy + all 5 rules, by default
result = engine.compare(task_name="email_classification", candidate_run_id="run-abc123")

result.summary.overall_severity   # "PASS" | "WARNING" | "CRITICAL"
result.summary.rules_failed       # count of non-PASS rules
result.comparison.new_failures    # record ids that regressed
```

`compare()` does, in order: resolve the baseline via the injected
`BaselineStrategy`; load both runs' full `EvaluationResult` via
`ArtifactRepository.load_result()`; hand them to `DiffEngine.diff()`,
which is a pure function producing a `RunComparison` — per-metric deltas
(`baseline_value`, `candidate_value`, `delta`, `percent_change`), and
every prediction classified as `new_failure` / `resolved_failure` /
`unchanged_failure` / `changed_output`; run every configured
`RegressionRule` against that `RunComparison`; combine the resulting
severities; return a `RegressionResult` bundling the comparison, every
`RuleResult`, and the `RegressionSummary`. A rule that raises is logged
and skipped — like a failing `Metric` in Phase 5, one bad rule never
invalidates the whole comparison.

`DiffEngine` never looks at raw email text or a schema — it only ever
compares the metric/prediction values two `EvaluationResult`s already
contain, matched by `record_id`. `overall_regression_score` is
`len(new_failures) / total_unique_records` across both runs (`0.0` if
there are no records at all).

### Rule plugins

```python
from veris.regression.rules.base import RegressionRule
from veris.regression.rules.registry import register_rule
from veris.regression.results import RunComparison
from veris.regression.reports import RuleResult

class MyRule(RegressionRule):
    name = "my_rule"
    def evaluate(self, comparison: RunComparison) -> RuleResult:
        ...
        return RuleResult(rule_name=self.name, severity="WARNING", passed=False, message="...")

register_rule("my_rule", MyRule)
```

Four of the five built-in rules are metric-threshold checks and share a
single base class, `ThresholdMetricRule`, so each is a ~30-line subclass
declaring only a metric name, a direction, and two thresholds:

| Rule | Metric | Direction | Warning | Critical |
|---|---|---|---|---|
| `AccuracyDropRule` | `accuracy` | decrease is bad | 0.02 | 0.05 |
| `LatencyIncreaseRule` | `latency` | increase is bad | 200 ms | 1000 ms |
| `CostIncreaseRule` | `cost` | increase is bad | 0.01 | 0.05 |
| `SummaryScoreDropRule` | `summary_judge` | decrease is bad | 0.05 | 0.15 |
| `TokenSpikeRule` | `token_usage` | increase is bad | 1000 | 5000 |

`ThresholdMetricRule.evaluate()` looks up the relevant `MetricDelta` from
the `RunComparison` (`PASS` with an explanatory message if that metric
wasn't computed on this run), computes the signed change accounting for
`direction`, and returns `PASS` / `WARNING` / `CRITICAL` by comparing that
change against the two configured thresholds. Adding a rule — threshold-
based or not — is one new class plus one `register_rule()` call;
`RegressionEngine` and every other rule are untouched.

### Severity system

```python
from veris.regression.severity import register_severity, combine_severities, list_severities

list_severities()                          # ['PASS', 'WARNING', 'CRITICAL']
combine_severities(["PASS", "CRITICAL"])   # 'CRITICAL' — highest rank wins
register_severity("BLOCKER", rank=3)       # add a new level above CRITICAL
```

Severity is a rank registry (`severity.py`), not a Python `Enum` — the
same self-registration pattern used for LLM providers, task handlers, and
metrics. `PASS=0`, `WARNING=1`, `CRITICAL=2` are pre-registered at import
time; `combine_severities()` (used by `RegressionEngine` to roll up every
rule's individual severity into one `overall_severity`) is `max` by rank
and is defined entirely in terms of the registry, so a new severity level
never requires touching the engine or any rule.

### Artifact comparison and reporting models

| Model | Represents |
|---|---|
| `RunMetadata` | One run's identity, timing, and metric snapshot — enough to pick a baseline without loading full artifacts. |
| `RunHistory` | All of one task's `RunMetadata`, in run order. |
| `BaselineReference` | Which strategy resolved a baseline, to which `run_id`, and why (`details`). |
| `MetricDelta` | One metric's baseline value, candidate value, absolute delta, and percent change. |
| `PredictionDelta` | One record's before/after outputs and its failure-status classification. |
| `RunComparison` | The full output of `DiffEngine.diff()` — every `MetricDelta`, every `PredictionDelta`, and the overall regression score. |
| `RuleResult` | One rule's verdict: severity, pass/fail, human-readable message, structured details. |
| `RegressionSummary` | The rolled-up verdict for a whole comparison: `overall_severity`, `rules_passed`/`rules_failed`, `overall_regression_score`. |
| `RegressionResult` | Everything: the `RunComparison`, every `RuleResult`, and the `RegressionSummary`. What `RegressionEngine.compare()` returns. |
| `ComparisonManifest` | Describes where a persisted comparison's data lives — returned by `ComparisonRepository.save_comparison()` (see [Persistent storage](#persistent-storage-runstore-and-sqlite)). |

### Storage interfaces

`regression/repository.py` defines two more pure abstract interfaces,
following the exact same pattern as Phase 5's `RunRepository` /
`EvaluationRepository`: `RunHistoryRepository` (implemented by
`ArtifactRunHistoryRepository` since Phase 6, and by `SQLiteRunHistoryRepository`
as of Phase 7) and `ComparisonRepository` (`save_comparison` /
`get_comparison` / `list_comparisons`, implemented directly by
`SQLiteRunStore` as of Phase 7 — see
[Persistent storage](#persistent-storage-runstore-and-sqlite)).
`tests/regression/test_repository.py` still proves both interfaces are
independently implementable via minimal in-memory adapters, unrelated to
either concrete backend.

### Extending the engine

1. **New baseline logic:** implement `BaselineStrategy.resolve()` in a new
   file under `baseline/`, pass an instance to `RegressionEngine(...)`.
2. **New regression check:** implement `RegressionRule.evaluate()` (or
   subclass `ThresholdMetricRule`) in a new file under `rules/`, call
   `register_rule(...)`, import it from `rules/__init__.py`.
3. **New severity level:** call `register_severity(name, rank)` — no
   engine or rule changes required.
4. **New persisted storage backend:** implement `RunStore` (or the legacy
   `RunHistoryRepository` / `ComparisonRepository` ports directly) against
   a different database; nothing that depends on the abstract interfaces
   needs to change.

None of these require touching `engine.py`, `diff.py`, or `severity.py`.

## Persistent storage (RunStore and SQLite)

`src/veris/storage/` is Veris' persistence layer. The goal isn't "add
SQLite" — it's the *first backend* behind `RunStore`, a port designed so
PostgreSQL, DuckDB, or a cloud store could replace SQLite later without
touching `EvaluationRunner`, `RegressionEngine`, or any rule/metric/baseline
strategy. Diagrams: [`persistent-storage.md`](docs/architecture/persistent-storage.md).

### RunStore

```python
from veris.storage.run_store import RunStore
```

`RunStore` is an abstract interface with no SQLAlchemy (or any backend
detail) in its signatures — every method takes and returns plain Pydantic
models already defined by `veris.evaluation` and `veris.regression`
(`EvaluationResult`, `EvaluationSummary`, `ArtifactManifest`, `RunMetadata`).
Its responsibilities map directly onto real engineering needs:

| Method | Responsibility |
|---|---|
| `save_run(result, tags=())` | Persist a complete run — task, predictions, metrics, artifact manifest, tags — as one transaction. |
| `get_run(run_id)` | Load a run's full `EvaluationResult`, including every prediction. |
| `get_summary(run_id)` | Load a run's `EvaluationSummary` without its predictions. |
| `get_artifact_manifest(run_id)` | Load a run's artifact manifest. |
| `get_run_metadata(run_id)` | Load a run's lightweight `RunMetadata`, including current tags. |
| `list_runs(task_name=None)` / `query_runs(...)` | List or filter runs by task, provider, model, prompt/dataset version, tag, or date range. |
| `get_latest_run(task_name)` | The most recently started run for a task. |
| `get_best_run(task_name, metric_name)` | The run with the highest value for a given metric. |
| `get_baseline_run(task_name, tag)` | The most recent run for a task carrying a given tag. |
| `tag_run(run_id, tag)` / `get_runs_by_tag(tag, task_name=None)` | Assign and query tags. |
| `delete_run(run_id)` | Delete a run and everything that belongs to it. |

Nothing in Phases 1–6 was changed to depend on `RunStore` — `EvaluationRunner`
and `RegressionEngine` keep their zero-config filesystem defaults from
Phases 5 and 6. `RunStore` is an additional backend a caller opts into via
constructor injection (e.g. handing a `SQLiteRunHistoryRepository` to a
`BaselineStrategy` instead of the default `ArtifactRunHistoryRepository`),
never a forced dependency.

### SQLite backend

```python
from veris.storage import create_default_run_store

store = create_default_run_store()  # sqlite:///./veris.db by default
metadata = store.save_run(result, tags=["baseline"])
loaded = store.get_run(metadata.run_id)
```

`SQLiteRunStore` implements `RunStore` using SQLAlchemy 2.x's ORM (`Mapped`
/ `mapped_column`) against eight normalized tables — `runs`, `tasks`,
`metrics`, `predictions`, `artifacts`, `run_tags`, `comparisons`,
`rule_results` — with real foreign keys and cascade deletes, not one big
JSON blob per run. JSON columns are used only where the rest of Veris
already treats a field as an opaque dict (a task's `configuration`, a
metric's `details`, a prediction's `input`/`expected_output`/`actual_output`)
— never for anything a query filters on.

It's built as a facade over four single-responsibility, independently
testable helpers, composed rather than inherited:

| Component | Responsibility |
|---|---|
| `_RunWriter` | `save_run`, `save_summary_only`, `tag_run`, `delete_run` — every write path. |
| `_RunReader` | `get_run`, `get_summary`, `get_artifact_manifest`, `get_run_metadata` — single-run loads. |
| `_RunQueries` | `list_runs`, `query_runs`, `get_latest_run`, `get_best_run`, `get_baseline_run`, `get_runs_by_tag`. |
| `_ComparisonStore` | Implements Phase 6's `ComparisonRepository` directly: `save_comparison`, `get_comparison`, `list_comparisons`, plus `query_comparisons` (filter by severity/date — "runs by severity" is really "comparisons by severity", since severity only exists relative to a baseline). |

`Database` (`database.py`) owns the SQLAlchemy engine and a locked
`sessionmaker`; every store method opens and closes its own short-lived
`Session` rather than holding one across calls.

### Transactions

`save_run` persists a run's `RunRow`, `TaskRow`, every `MetricRow` and
`PredictionRow`, its `ArtifactRow`, and every requested `RunTagRow` inside
a single `session.begin()` block. That block commits on normal exit and
rolls back — re-raising whatever went wrong — on *any* exception, not just
a database error. `test_save_run_rolls_back_on_failure` proves this by
injecting a failure partway through row construction and asserting
`store.list_runs()` is empty afterward: no partial persistence, ever.

SQLite itself only allows one writer at a time, and an in-memory SQLite
database goes further — it's reachable only through the single physical
connection that created it (`StaticPool`). `Database.session()` holds an
internal lock for each session's lifetime, so concurrent calls from
multiple threads are serialized rather than corrupting that shared
connection's state; `tests/storage/test_concurrency.py` exercises this
with a `ThreadPoolExecutor` hammering `save_run` and `tag_run` concurrently.

### Schema versioning

Every `RunRow` carries `schema_version`, `migration_version`, `created_at`,
and `updated_at` (`orm/base.py` defines the current `SCHEMA_VERSION` /
`MIGRATION_VERSION` constants, currently both `1`). `updated_at` advances
on any later mutation (e.g. `tag_run`); `created_at` never changes. No
migration framework (Alembic or similar) exists yet — deliberately: these
columns exist so a future migration tool has something to key off of, not
because a migration has been needed yet. See
[Future improvements](#future-improvements) below.

One more subtlety these columns solve for free: SQLite has no native
timezone-aware timestamp type, so a naive `DateTime` column would silently
drop tzinfo on every value — breaking every Pydantic model in this
codebase, all of which require timezone-aware timestamps. `orm/base.py`
defines `TZDateTime`, a `TypeDecorator` that converts to naive UTC on
write and reattaches UTC tzinfo on read, used for every datetime column in
the schema.

### Tagging

```python
store.tag_run(run_id, "baseline")
store.tag_run(run_id, "release-v1.2")  # a run can carry many tags
store.get_runs_by_tag("production")
store.get_baseline_run("email_classification", tag="baseline")
```

Tags are many-to-many: one run can carry many tags (`production`,
`release-v1.2`, `experiment`, `candidate`, `customer-demo`, ...), and
multiple runs can carry the same tag over time. `tag_run` is idempotent —
re-applying an existing tag is a no-op, verified under real concurrent
load in `test_concurrent_tag_run_calls_do_not_duplicate_tags`. Because a
tag isn't guaranteed to point at a single run, `get_baseline_run` resolves
ties by picking the most recently started run carrying that tag — a
documented policy choice, not an arbitrary one.

### Query layer

Every query need in Part E of the spec maps onto `RunStore`:

| Need | Method |
|---|---|
| Latest run | `get_latest_run(task_name)` |
| Best accuracy (or any metric) | `get_best_run(task_name, metric_name)` |
| Runs by task / provider / prompt version / dataset version | `query_runs(task_name=, provider=, prompt_version=, dataset_version=)` |
| Runs by tag | `query_runs(tag=)` / `get_runs_by_tag(tag)` |
| Date range | `query_runs(started_after=, started_before=)` |
| Named baseline | `get_baseline_run(task_name, tag)` |
| Runs by severity | `query_comparisons(severity=)` on `SQLiteRunStore` |
| Comparison history | `list_comparisons(task_name)` / `query_comparisons(...)` |

Filters on `query_runs` combine with AND; every filter is optional.

### Repository implementations (Part H)

Every repository interface introduced in Phases 5 and 6 now has a
concrete SQLite implementation, each a thin adapter delegating to a shared
`SQLiteRunStore` rather than duplicating persistence logic:

| Interface (introduced) | Concrete adapter |
|---|---|
| `RunRepository` (Phase 5) | `SQLiteRunRepository` |
| `EvaluationRepository` (Phase 5) | `SQLiteEvaluationRepository` |
| `RunHistoryRepository` (Phase 6) | `SQLiteRunHistoryRepository` |
| `ComparisonRepository` (Phase 6) | `SQLiteRunStore` (implements it directly) |

Each adapter catches `veris.storage.exceptions.*` and re-raises the exact
exception type its interface originally declared (`EvaluationError`,
`RunNotFoundError`, `BaselineNotFoundError`) — callers coded against the
Phase 5/6 interfaces never see a storage-specific exception type, exactly
like `ArtifactRunHistoryRepository` already did for `ArtifactNotFoundError`.

### Exporters

```python
from veris.storage.exporters import export_run_to_csv, export_run_to_json

export_run_to_json(result)  # pretty-printed JSON, round-trips via EvaluationResult.model_validate_json
export_run_to_csv(result)   # one row per prediction; expected/actual_output embedded as JSON strings
```

Both functions take an already-loaded `EvaluationResult` — from
`RunStore`, `FileSystemArtifactRepository`, or anywhere else — rather than
a `run_id` plus a specific store, so a future HTML reporting layer can
reuse the exact same data these functions already consume without a
storage dependency of its own.

### Configuration

`StorageSettings` (`src/veris/storage/config.py`) reads
`VERIS_STORAGE_`-prefixed env vars: `DATABASE_URL` (defaults to
`sqlite:///./veris.db`). `create_default_run_store()` uses it when no
explicit URL is passed, creating the schema on first use if it doesn't
already exist.

## Reporting (HTML dashboards)

`src/veris/reporting/` is Veris' primary user-facing feature: it turns an
`EvaluationResult` — plus, optionally, a `RegressionResult` and run
history — into a standalone HTML dashboard that looks like an internal
engineering tool, not a generated artifact. It never recomputes a metric
or a regression rule; it only reads what Phases 5-7 already produced.
Diagrams: [`reporting-layer.md`](docs/architecture/reporting-layer.md).

### ReportBuilder

```python
from veris.reporting import ReportBuilder, ReportRequest

request = ReportRequest(
    result=evaluation_result,        # required: the run being reported on
    regression=regression_result,     # optional: a baseline-vs-candidate comparison
    run_metadata=run_metadata,        # optional: tags + storage bookkeeping, from a RunStore
    artifact_manifest=manifest,       # optional: where this run's artifacts live
    history=prior_runs,               # optional: for trend/timeline charts
    comparison_history=prior_comparisons,  # optional: for regression charts
)
view_model = ReportBuilder().build(request)
```

`ReportRequest` is the *only* thing `ReportBuilder` depends on, and it's a
plain bundle of Pydantic models already defined by `veris.evaluation` and
`veris.regression` — never a live `RunStore`, never a filesystem path.
Whoever constructs the request is responsible for loading that data
first (e.g. from `RunStore.get_run()` / `.query_runs()` / `.get_comparison()`,
or from `FileSystemArtifactRepository`), which is what keeps the
reporting layer backend-agnostic: it works identically whether the data
came from SQLite, the filesystem, or an in-memory test fixture.

`ReportBuilder.build()` composes nine independent section builders and
one chart-building step into a single `ReportViewModel` — **the only
thing any template ever sees**. `EvaluationResult`, `RegressionResult`,
and `RunMetadata` never reach a template.

### View models

Every section builder returns a typed, already-formatted view model —
percentages are `"92.3%"` strings, not `0.923` floats; severities are
`Badge` objects with a CSS variant, not raw strings:

| View model | Populated by |
|---|---|
| `OverviewSection` | `sections/overview.py` — status badge, success rate, duration |
| `MetricSection` | `sections/metrics.py` — every metric, with baseline/delta/trend when a comparison exists |
| `RegressionSection` | `sections/regression.py` — severity, regression score, failure counts |
| `RuleResultsSection` | `sections/rule_results.py` — one row per regression rule verdict |
| `PredictionSection` | `sections/predictions.py` — per-record diffs, capped and sorted by severity |
| `ArtifactSection` | `sections/artifacts.py` — where artifacts live, and what files exist |
| `RunMetadataSection` | `sections/run_metadata.py` — identity, provenance, tags |
| `TimelineSection` | `sections/timeline.py` — prior runs, chronologically |
| `StorageMetadataSection` | `sections/storage_metadata.py` — schema/migration version, only for SQLite-backed runs |
| `ChartSection` | `charts/builder.py` — every chart that had enough data to render |

`formatting.py` is the one place that knows a metric named `"latency"` is
measured in milliseconds — no template and no other section builder
duplicates that knowledge. `ReportViewModel` (`view_models/report.py`)
bundles all nine plus `ChartSection` into the object `HtmlRenderer` and
every exporter actually consume.

### Section architecture

Each of the nine section builders is a pure function: domain models in,
a section view model (or `None`, if that data wasn't supplied) out. None
of them import Jinja2, Plotly, or each other. Adding a tenth section —
say, a cost-breakdown-by-category section — means:

1. A new file under `sections/` with one `build_..._section()` function.
2. One new field on `ReportViewModel`.
3. One new line in `ReportBuilder.build()`.
4. One new template partial under `templates/sections/`.

No existing section builder, chart builder, or template changes.

### Chart architecture

```python
from veris.reporting.charts import build_chart_section

chart_section = build_chart_section(request)  # dict[name, RenderedChart]
```

Eight charts, each a `plotly.graph_objects.Figure | None` — `None` when
there isn't enough data (fewer than two data points), silently omitted
rather than erroring:

| Chart | Built from |
|---|---|
| Accuracy / Latency / Cost / Token Usage Trend | `charts/trends.py` — one shared generic line-chart helper, four thin wrappers (mirrors `ThresholdMetricRule` from Phase 6) |
| Category Accuracy | `charts/category_accuracy.py` — the current run's `category_accuracy` metric breakdown |
| Regression Timeline | `charts/regression_charts.py` — regression score over time |
| Severity Distribution | `charts/regression_charts.py` — PASS/WARNING/CRITICAL counts as a pie chart |
| Run Timeline | `charts/run_timeline.py` — run duration over time, colored by outcome |

`charts/base.py::render_chart()` is the one place a `Figure` becomes an
embeddable `RenderedChart` (an HTML `<div>`+`<script>` fragment via
`to_html(full_html=False, include_plotlyjs=False)`) — charts are fully
rendered *before* any template runs; templates only place the finished
fragment.

### Standalone HTML generation

```python
from veris.reporting import HtmlRenderer, build_report_manifest

manifest = build_report_manifest(request, view_model)
html = HtmlRenderer().render(view_model, manifest)
```

`HtmlRenderer` uses Jinja2 (`FileSystemLoader` over `templates/`) and
inlines everything into one document: `static/report.css` and
`static/report.js` go into `<style>`/`<script>` tags, and — only when at
least one chart exists — the full Plotly.js bundle is embedded exactly
once in `<head>`, ahead of every chart's own script. The result has zero
external dependencies (no CDN, no `<link>`, no separate asset files) and
can be opened from disk, emailed, or hosted as a single static file.

Styling (`static/report.css`) is a from-scratch internal-dashboard look:
cards (collapsible via native `<details>`), tables, colored status
badges, diff-highlighted table rows (new/resolved/unchanged failures,
changed output — distinct background colors), a sticky left-hand nav that
tracks scroll position, and full dark-mode support (`prefers-color-scheme`
plus a persisted manual toggle). No animations beyond native `<details>`
open/close.

### Report manifest

```python
manifest.run_id            # the run this report covers
manifest.generated_at      # when it was built
manifest.schema_version    # the report manifest's own schema version (not the run's storage schema)
manifest.report_version    # the ReportBuilder/renderer output format version
manifest.included_sections # e.g. ["overview", "metrics", "predictions", "run_metadata", "regression", ...]
manifest.chart_versions    # {"accuracy_trend": "1.0", ...} — only charts that actually rendered
```

`build_report_manifest()` (`manifest.py`) derives this purely from the
`ReportViewModel` already built — it never re-inspects the original
request. `chart_versions` and the future PDF export both key off this
same manifest.

### Export formats

```python
from veris.reporting import export_report, list_export_formats

list_export_formats()                        # ['html', 'json', 'markdown']
export_report("html", view_model, manifest)   # the full standalone document
export_report("json", view_model, manifest)   # {"manifest": ..., "report": ...}, pretty-printed
export_report("markdown", view_model, manifest)  # headings + tables, for PRs/Slack
```

`exporters/registry.py` is a self-registering dict, exactly like the
metrics/rules/providers pattern from earlier phases —
`register_exporter(name, fn)` — so PDF export later is one new module
(`exporters/pdf.py`) calling `register_exporter("pdf", ...)`, imported
from `exporters/__init__.py`; `export_report()` itself never changes.

## Notification platform and drift detection

`src/veris/notifications/` turns Veris from a passive reporting tool into
an active monitoring one: it detects regressions and gradual quality
degradation and notifies engineers automatically. Every input is a plain
model earlier phases already produce (`RegressionResult`, `RunMetadata`
from `RunStore` history) — nothing here recomputes a metric or a
regression rule, and nothing here is Slack-specific. Diagrams:
[`notification-platform.md`](docs/architecture/notification-platform.md).

### Notification architecture

```python
from veris.notifications import NotificationMessage, NotificationDispatcher
from veris.notifications.channels import ConsoleChannel

message = NotificationMessage(
    title="Regression Detected: email_classification",
    body="...",
    severity="CRITICAL",       # a registered severity — the same rank registry from Phase 6
    summary_fields={"Task": "email_classification"},
    links={"Report": "https://reports/run-42"},
    created_at=...,
)
dispatcher = NotificationDispatcher([ConsoleChannel()])
results = await dispatcher.dispatch(message)  # list[NotificationResult]
```

| Component | Responsibility |
|---|---|
| `NotificationMessage` | Presentation-neutral: title, body, severity, key/value fields, links. No provider ever leaks into this model. |
| `NotificationResult` | One channel's outcome: success, error, timestamp, channel-specific response metadata. |
| `NotificationChannel` | The port every provider implements: one abstract async `send()`. |
| `NotificationDispatcher` | Fans one message out to every configured channel concurrently, isolating each channel's failure into a `NotificationResult` rather than raising. |
| `NotificationConfig` | `VERIS_NOTIFICATIONS_`-prefixed settings: enabled channels, Slack/webhook URLs, dedup/rate-limit tuning. |
| `NotificationTemplate` | Builds a `NotificationMessage` from typed domain data; never formats for a specific channel. |

A channel that raises inside `send()` never aborts the fan-out —
`NotificationDispatcher._send_one` catches it and synthesizes a failed
`NotificationResult`, the same failure-isolation discipline
`PredictionExecutor` and `RegressionEngine._evaluate_rules` already use.

### Providers

```python
from veris.notifications.channels import ConsoleChannel, MockChannel, SlackChannel, WebhookChannel

SlackChannel("https://hooks.slack.com/services/...")   # Incoming Webhook, Block Kit payload
WebhookChannel("https://example.com/hook", headers={"Authorization": "Bearer ..."})
ConsoleChannel()   # prints to stdout; zero configuration
MockChannel()      # records sent messages in memory; used throughout the test suite
```

`SlackChannel` and `WebhookChannel` share one small HTTP POST helper
(`channels/_http.py`) built on `httpx.AsyncClient` — both accept an
injected client, which is how every test in this repository exercises
them against `httpx.MockTransport` instead of a real network call. No
test in `tests/notifications/` ever sends a real Slack message.
`NotificationDispatcher` accepts any list of channels, so Slack, a
generic webhook, and the console can all be active — and receive the same
message — simultaneously.

### Alert policies

```python
from veris.notifications.policies import (
    AlertContext, RegressionAlertPolicy, SeverityAlertPolicy,
    LatencyAlertPolicy, CostAlertPolicy, DriftAlertPolicy,
)
from veris.notifications.evaluator import AlertEvaluator

context = AlertContext(run_metadata=..., regression=comparison, drift=drift_result)
evaluator = AlertEvaluator([RegressionAlertPolicy(), SeverityAlertPolicy(), DriftAlertPolicy()])
decisions = evaluator.evaluate(context)           # list[AlertDecision], failures isolated
overall = evaluator.overall_severity(decisions)   # combine_severities(), same registry as Phase 6
```

Every policy implements `AlertPolicy.evaluate(context: AlertContext) -> AlertDecision`
and reads only the slice of `AlertContext` it needs, returning
`should_alert=False, severity="PASS"` — never raising — when its
required data isn't present:

| Policy | Reacts to | Judges |
|---|---|---|
| `RegressionAlertPolicy` | `context.regression` | The comparison's magnitude — regression score and new-failure count, independent of the rules' own severity. |
| `SeverityAlertPolicy` | `context.regression` | The regression engine's own `overall_severity` verdict directly. |
| `LatencyAlertPolicy` | `context.run_metadata` | The latest run's absolute average latency against configurable warning/critical thresholds. |
| `CostAlertPolicy` | `context.run_metadata` | The latest run's absolute total cost against configurable warning/critical thresholds. |
| `DriftAlertPolicy` | `context.drift` | Whether a `DriftEngine` trend analysis crossed its degradation threshold — the only policy reacting to a multi-run trend rather than a single run or comparison. |

`LatencyAlertPolicy` and `CostAlertPolicy` both subclass
`AbsoluteMetricThresholdPolicy` (`policies/base.py`) — the absolute-value
counterpart to `ThresholdMetricRule` from Phase 6, which compares a
*change*; this compares one run's own value. `AlertEvaluator.evaluate()`
wraps every policy call in try/except, logging and skipping a policy that
raises rather than aborting the others, then combines every alerting
decision's severity with the exact same `combine_severities()` function
`RegressionEngine` uses — notification severity and regression severity
are never two different concepts sharing the same three names.

### Drift engine

```python
from veris.notifications.drift import DriftEngine

engine = DriftEngine(degradation_threshold=0.05)
result = engine.analyze_accuracy(history, window=5)  # DriftResult | None

result.trend           # "improving" | "degrading" | "stable"
result.is_degrading    # True only once the change also clears degradation_threshold
result.recent_average  # moving average over the most recent `window` runs
result.previous_average
result.percent_change  # (recent - previous) / previous, or None if previous_average is 0
```

`DriftEngine` operates entirely on `list[RunMetadata]` — the same
lightweight shape `RunStore.query_runs()` / `list_runs()` already
return — and never recomputes a metric; it only reads
`RunMetadata.metric_values`, which `EvaluationRunner`'s metrics already
computed. One generic `analyze()` method (rolling/moving average,
windowed computation, trend classification) powers three named
convenience wrappers — `analyze_accuracy()`, `analyze_latency()`,
`analyze_cost()` — mirroring the shared-helper-plus-thin-wrappers pattern
`charts/trends.py` already established in Phase 8. `trend` and
`is_degrading` are deliberately separate fields: a small wobble is
classified as `"degrading"` as soon as it points the wrong way, but
`is_degrading` (what `DriftAlertPolicy` actually reacts to) only trips
once the change clears `degradation_threshold` — this is "gradual,
sustained degradation," not "one noisy run."

### Notification templates

```python
from veris.notifications.templates import (
    EvaluationCompletedTemplate, RegressionTemplate, SlowDriftWarningTemplate,
    SystemErrorTemplate, DailySummaryTemplate,
)

RegressionTemplate(regression_result, report_url="https://reports/run-42").render()
```

Every template implements `NotificationTemplate.render() -> NotificationMessage`
and is constructed with whatever typed domain data it needs — mirroring
`BaselineStrategy`/`RegressionRule` from Phase 6 (construct with context,
then produce output). None of them format for a specific channel; that
stays entirely inside `NotificationChannel`.

| Template | Built from | Severity |
|---|---|---|
| `EvaluationCompletedTemplate` | `EvaluationSummary` | Always `PASS` — informational, not an alert. |
| `RegressionTemplate` | `RegressionResult` | Matches `RegressionSummary.overall_severity` exactly. Covers both "Regression Detected" and "Critical Regression" from one class — same data shape, the title's tone follows the severity already on the result. |
| `SlowDriftWarningTemplate` | `DriftResult` | Always `WARNING` — a gradual signal, distinct from a single-run `CRITICAL` regression. |
| `SystemErrorTemplate` | An `Exception` (or plain string) + context dict | Always `CRITICAL`. The only template reporting on Veris' own health, not a model's results. |
| `DailySummaryTemplate` | `NotificationDigest` | Matches the digest's `overall_severity`. |

Every template sets `metadata["dedup_key"]` explicitly (e.g.
`f"regression:{task_name}:{candidate_run_id}"`) rather than relying on
`NotificationMessage`'s title-based fallback — this is what makes
deduplication actually scope correctly per run/task/metric instead of
colliding on generic titles.

### Deduplication

```python
from datetime import timedelta
from veris.notifications import Deduplicator, NotificationDispatcher

dedup = Deduplicator(cooldown=timedelta(hours=1), rate_limit_count=10, rate_limit_window=timedelta(hours=1))
dispatcher = NotificationDispatcher([...], deduplicator=dedup)
```

`Deduplicator` is purely in-memory, keyed off `NotificationMessage.dedup_key`:

- **Cooldown** — a second message sharing a dedup key within `cooldown` is suppressed (duplicate suppression is the same mechanism as cooldown: an identical alert firing again immediately *is* a duplicate).
- **Rate limiting** — no more than `rate_limit_count` sends per dedup key within `rate_limit_window`, regardless of cooldown.
- **Grouping** — `group_key()` clusters messages by `metadata["task_name"]` (falling back to the dedup key), for callers that want to batch related alerts before digesting them.

`NotificationDispatcher.dispatch()` checks `should_send()` before
contacting any channel and calls `record_sent()` immediately after
deciding to proceed — a suppressed message returns `[]` and never reaches
a single channel. This is deliberately a *different* anti-spam mechanism
from the digest below: `Deduplicator` stops the *same* alert repeating
too soon; digesting stops *many different* alerts from becoming many
different messages.

### Digest

```python
from veris.notifications.digest import build_digest
from veris.notifications.templates import DailySummaryTemplate

digest = build_digest(
    "email_classification",
    recent_comparisons,           # list[RegressionResult]
    drift_results=[drift_result], # optional, enriches the trend summary
    report_links={"run-42": "https://reports/run-42"},
)
message = DailySummaryTemplate(digest).render()
```

`NotificationDigest` rolls up a task's recent comparisons into one
periodic summary instead of one notification per regression:

- **Run information** — `task_name`, `runs_evaluated`.
- **Overall verdict** — `overall_severity`, computed with `combine_severities()` across every covered comparison.
- **Regression / improvement counts** — `regressions_detected` (new failures or non-PASS severity), `improvements_detected` (resolved failures with no new ones).
- **Top failing metrics** — the metric names whose rule failed most often across the covered comparisons, worst first.
- **Report links** — `run_id -> URL`, passed through unchanged.
- **Trend summary** — a one-sentence human summary; prioritizes a degrading `DriftResult` over per-comparison severity when both are available.

## CI/CD integration and SCM platform

`src/veris/pipeline/` turns Veris into a platform that automatically
evaluates pull requests, detects regressions, comments on code reviews,
notifies engineers, and blocks merges when configured. It orchestrates
every earlier phase — `EvaluationRunner`, `RegressionEngine`,
`ReportBuilder`, `NotificationDispatcher`, `RunStore` — without
duplicating any of their logic, and it is not GitHub-specific: GitHub is
the first `SCMProvider`, not a special case baked into the pipeline.
Diagrams: [`pipeline-platform.md`](docs/architecture/pipeline-platform.md).

### Pipeline architecture

```python
from veris.pipeline import PipelineContext, create_default_evaluation_pipeline
from veris.evaluation.models import EvaluationTask

task = EvaluationTask(task_name="email_classification", description="PR check",
                       provider="mock", model="gpt-4o-mini", metrics=["accuracy", "latency"])
context = PipelineContext(task=task, branch="feature/x", commit_sha="abc123", pr_number=42)

evaluation_pipeline = create_default_evaluation_pipeline()
result = await evaluation_pipeline.run(context)   # PipelineResult

result.status      # SUCCESS | FAILED | PARTIAL | BLOCKED
result.exit_code    # ExitCode: SUCCESS=0, PIPELINE_FAILED=1, REGRESSION_DETECTED=2, MERGE_BLOCKED=3
```

| Component | Responsibility |
|---|---|
| `PipelineContext` | The one intentionally *mutable* model in Veris — an accumulator each `PipelineStep` reads from and attaches its own output to, unlike every other frozen domain model. |
| `PipelineStep` | The port every stage implements: one abstract async `run(context) -> context`, plus a `required: bool` class attribute. |
| `Pipeline` | Runs an ordered list of steps, isolating each one's failure into a `StepResult`. A required step's failure halts the run (remaining steps are `SKIPPED`); an optional step's failure is recorded but the run continues, downgrading the outcome to `PARTIAL`. |
| `MergePolicy` | One configurable class (not a plugin family) deciding whether a comparison's severity should block a merge, with per-branch exemptions. |
| `EvaluationPipeline` | Composes a `Pipeline` with a `MergePolicy` — runs the steps, then refines `SUCCESS` into `REGRESSION_DETECTED` or `BLOCKED` based on the resulting `RegressionResult`. |

`Pipeline` and `EvaluationPipeline` import nothing from `veris.pipeline.scm`
— that is what makes this package CI-provider *and* SCM-provider agnostic
at the same time: the pipeline only ever produces a `PipelineResult`, and
SCM reporting is composed on top of that result by the CLI, one layer up.

### Pipeline steps

```python
from veris.pipeline.steps import (
    LoadPromptStep, LoadDatasetStep, EvaluationStep,
    RegressionStep, PersistenceStep, ReportingStep, NotificationStep,
)
```

| Step | Required | Wraps | Notes |
|---|---|---|---|
| `LoadPromptStep` | Yes | `PromptLoader` | Fails fast under its own name before the expensive `EvaluationStep` runs. |
| `LoadDatasetStep` | Yes | `GoldenDatasetLoader` | Same fail-fast rationale — deliberately duplicates *checking* the dataset loads, never the loading *mechanism* itself. |
| `EvaluationStep` | Yes | `EvaluationRunner` | Runs the task, then derives an initial `RunMetadata` directly from the result (no `RunStore` required). |
| `RegressionStep` | Yes | `RegressionEngine` | A task's first-ever run has no baseline; `BaselineNotFoundError` is caught and treated as "nothing to compare yet," not a step failure. |
| `PersistenceStep` | No | `RunStore` / `ComparisonRepository` | A no-op when no store is configured — persistence is opt-in, matching every other Veris zero-config default. |
| `ReportingStep` | No | `ReportBuilder` + HTML exporter | Writes the standalone HTML report and sets `report_url` (a hosted URL if `public_url_prefix` is configured, otherwise a local path). |
| `NotificationStep` | No | `AlertEvaluator` + `NotificationDispatcher` | Picks `RegressionTemplate` when a non-PASS comparison fired an alert, otherwise `EvaluationCompletedTemplate`. |

Every step is independently constructible and testable — none of them
require a full pipeline run to exercise. `required=False` on the last
three is what gives the pipeline partial failure recovery: a broken
`ReportingStep` never prevents `NotificationStep` from running, it only
downgrades the overall result to `PARTIAL`.

### SCM abstraction

```python
from veris.pipeline.scm import SCMProvider, GitHubProvider, MockSCMProvider, CommitState, CheckConclusion

provider: SCMProvider = GitHubProvider(token=..., repo="owner/name")
await provider.post_pr_comment(pr_number=42, body=markdown)
await provider.set_commit_status(commit_sha=sha, state=CommitState.FAILURE,
                                  description="Critical regression", context="veris/evaluate")
await provider.create_check_run(commit_sha=sha, name="veris/regression",
                                 conclusion=CheckConclusion.FAILURE, title="...", summary=markdown)
await provider.set_workflow_summary(summary=markdown)
```

`SCMProvider` defines exactly four operations — PR comments, commit
status, check runs, workflow summaries — and merge blocking is
deliberately *not* a fifth one: it is the natural consequence of a check
run's `conclusion` or a commit status's `state` being set to a failing
value, exactly how GitHub (and GitLab, and Azure DevOps) branch
protection actually works. A future `GitLabProvider` implements the same
four methods with no change to the pipeline, the CLI, or the Markdown
renderer. `GitHubProvider` is a thin `httpx`-based REST client (mirroring
`SlackChannel`/`WebhookChannel`'s dependency-light style); every
operation except `set_workflow_summary` never raises for a delivery
failure — it reports `SCMOperationResult(success=False, error=...)`
instead, the same failure-isolation discipline used everywhere else in
Veris. `set_workflow_summary` is the one exception: GitHub Actions
exposes job summaries via a runner-local file (`$GITHUB_STEP_SUMMARY`),
not a REST endpoint. `MockSCMProvider` records every call in memory —
no test in this repository ever calls a real SCM API.

### PR comments (Markdown rendering)

```python
from veris.pipeline.markdown import render_pr_comment

body = render_pr_comment(
    task_name="email_classification", candidate_run_id="run-b",
    baseline_run_id="run-a", regression=regression_result,
    report_url="https://reports.example.com/run-b.html",
)
```

`render_pr_comment()` is a pure function — explicit typed parameters in,
a Markdown string out, mirroring the section-builder pattern from
`veris.reporting` — and it is the *only* place GitHub-flavored Markdown
is hardcoded anywhere in this package. The rendered comment includes the
overall verdict, run ids, the baseline used, a regression summary, a full
metric-deltas table, ranked top regressions/improvements, and a link to
the HTML report. Charts are deliberately not inlined (Plotly output isn't
practical inside a PR comment); the comment links to the full report
instead.

### Merge blocking

```python
from veris.pipeline.merge_policy import MergePolicy

policy = MergePolicy(block_severity="CRITICAL", exempt_branches=["experimental/x"])
decision = policy.evaluate(branch="main", overall_severity="CRITICAL")
decision.should_block   # True
```

Part F's four examples — block on critical regressions, allow warnings,
allow experimental branches, custom thresholds — are all expressible as
constructor parameters of this one class, not four different kinds of
judgment (unlike `AlertPolicy`, whose five implementations react to
genuinely different signals). `ExitCode` is the strongly typed contract a
CI runner branches on: `SUCCESS=0`, `PIPELINE_FAILED=1`,
`REGRESSION_DETECTED=2`, `MERGE_BLOCKED=3`.

### GitHub Actions workflows

| Workflow | Trigger | Purpose |
|---|---|---|
| `evaluate.yml` | `pull_request` (prompt/dataset/code paths), manual dispatch | Evaluates the PR's branch, comments on the PR, sets a commit status and check run, uploads the HTML report and run database as artifacts. |
| `report.yml` | `push` to `main`, manual dispatch | Regenerates the HTML report after a merge — never blocks anything, since the candidate has already merged. |
| `nightly.yml` | Scheduled cron, manual dispatch | Runs regression monitoring against `main`, then a scheduled drift check (`veris.pipeline.drift_check`) over the same run history, on one runner so no cross-job artifact hand-off is needed. |
| `release.yml` | `release: published`, manual dispatch | A stricter evaluation gate: `--block-severity WARNING` blocks on warnings too, and artifacts are retained for a full year. |

All four reuse the CI workflow's `astral-sh/setup-uv` + dependency
caching setup and invoke `python -m veris.pipeline` (or
`python -m veris.pipeline.drift_check`) with plain CLI flags — no
workflow hardcodes Python logic beyond argument assembly. `evaluate.yml`
runs under `pull_request` rather than `pull_request_target`, so it never
executes with elevated secrets against untrusted fork code.

### Workflow configuration models

```python
from veris.pipeline.config import PipelineConfig

config = PipelineConfig()   # trigger, threshold, branch_rule, artifact_retention,
                            # notification_behavior, caching — each independently overridable
merge_policy = config.to_merge_policy()
```

Six typed, validated Pydantic models back the declarative choices a
workflow author makes: `TriggerConfig` (branches, path filters, cron,
manual dispatch), `ThresholdConfig` (block/warning severities),
`BranchRuleConfig` (protected/exempt branches), `ArtifactRetentionConfig`
(retention days, what to upload), `NotificationBehaviorConfig` (when to
notify/comment), and `CachingConfig`. `PipelineConfig.to_merge_policy()`
is the single point where this configuration becomes an executable
`MergePolicy`.

### CLI entrypoints

```bash
uv run python -m veris.pipeline \
  --task-name email_classification --model gpt-4o-mini --provider mock \
  --metrics accuracy,latency,cost --branch feature/x --commit-sha abc123 \
  --pr-number 42 --database-url sqlite:///./veris.db \
  --github-token "$GITHUB_TOKEN" --github-repo owner/name

uv run python -m veris.pipeline.drift_check \
  --task-name email_classification --database-url sqlite:///./veris.db
```

`veris.pipeline.__main__` is the one place allowed to know both the
pipeline *and* an `SCMProvider` exist at once: it builds the
`EvaluationTask`/`PipelineContext` from flags, runs
`create_default_evaluation_pipeline()`, prints the outcome, and — only if
`--github-token`/`--github-repo` were given — reports the result back to
GitHub (PR comment, commit status, check run, workflow summary). SCM
reporting is best-effort: a failure there never changes the pipeline's
own exit code. `veris.pipeline.drift_check` is a second, small CLI that
composes only Phase 9 building blocks (`DriftEngine`,
`create_default_dispatcher`, `SlowDriftWarningTemplate`) against
`RunStore` history — no new drift logic, pure composition.

## FastAPI service layer and REST API

`src/veris/api/` exposes the whole Veris platform through a versioned
REST API. FastAPI exists *only* inside this package — every route calls
exactly one application service (`veris.api.services`), and every
service only composes existing engines (`EvaluationRunner`,
`RegressionEngine`'s persisted comparisons, `ReportBuilder`,
`NotificationDispatcher`, `EvaluationPipeline`, `RunStore`). No business
logic was duplicated to build this layer. Diagrams:
[`api-platform.md`](docs/architecture/api-platform.md).

### API architecture

```
src/veris/api/
├── app.py            create_app() — the only place FastAPI is wired up
├── config.py          APISettings (VERIS_API_ prefix)
├── routers/            HTTP layer — typed request/response models only
│   └── v1/                /api/v1/{health,runs,evaluations,regressions,reports,notifications,pipeline,config}
├── services/            Application services — compose existing engines
├── schemas/              Dedicated API contract models (never internal domain models)
├── dependencies/          FastAPI DI providers, reading from app.state
├── auth/                   Authenticator port + NoOp/APIKey implementations
├── middleware/              RequestID, Observability, SecurityHeaders
├── exceptions/               Typed APIError hierarchy + registered handlers
└── metrics.py                 Prometheus metric bundle
```

Every request flows: **router** (typed schema in/out) → **service**
(talks only in domain models: `RunMetadata`, `EvaluationResult`,
`RegressionResult`, ...) → **existing engine**. A router never touches
`RunStore`, `EvaluationRunner`, or any other engine directly — only its
injected service.

### Service layer

| Service | Wraps | Notes |
|---|---|---|
| `HealthService` | `RunStore` (optional) | Liveness always `True`; readiness checks the store responds. |
| `RunService` | `RunStore` | List/get/delete persisted runs. Pagination is in-memory (`RunStore` has no native `LIMIT`/`OFFSET`). |
| `EvaluationService` | `EvaluationRunner` + `RunStore` | Runs synchronously (the caller needs the generated `run_id` back); persistence is a background task. |
| `RegressionService` | `ComparisonRepository` | Depends on the portable port, not `SQLiteRunStore` directly — severity filtering happens in-memory. |
| `ReportService` | `ReportBuilder` + `RunStore` + `ComparisonRepository` | `generate_and_cache()` is the background-task entry point; `get_cached_html()` serves a warm cache. |
| `NotificationService` | `NotificationDispatcher` | Builds a test `NotificationMessage`; dispatch always runs as a background task. |
| `PipelineService` | `EvaluationPipeline` | A one-line wrapper — Phase 10's pipeline already *is* the CI/CD orchestration layer. |
| `ConfigService` | App/LLM/notification settings | Returns a sanitized snapshot — secrets are reported as booleans, never raw values. |

Services never import `veris.api.schemas` — they return domain models or
small service-local result types (e.g. `HealthService.ReadinessResult`).
Only routers map those into the API contract, via small `_to_response()`
helpers colocated with each router.

### Authentication

```python
from veris.api.auth import Authenticator, APIKeyAuthenticator, NoOpAuthenticator

# APISettings.auth_mode = "none" (default) -> NoOpAuthenticator, or
# APISettings.auth_mode = "api_key" -> APIKeyAuthenticator(settings.api_keys)
```

`Authenticator` is a two-method-free port (`authenticate(credential) -> AuthResult`,
raising `AuthenticationError` on failure) — completely framework-agnostic.
`create_app()` builds the configured implementation once at startup and
attaches it to `app.state.authenticator`; the FastAPI-specific glue lives
entirely in `auth/dependency.py`, which extracts a credential from either
the `Authorization: Bearer <token>` header or `X-API-Key`, preferring
`X-API-Key` when both are present. Every resource router (everything
except `/health`, `/ready`, `/version`, `/metrics`, and the docs UIs)
depends on `require_authentication`.

### Dependency injection

```python
def get_run_service(run_store: RunStore | None = Depends(get_run_store)) -> RunService:
    return RunService(run_store)
```

Every provider in `veris.api.dependencies` reads from `request.app.state`
— populated once in `create_app()`, never from a module-level global
(Part E). This is what makes two app instances (production, or a fresh
one per test) fully independent: nothing is shared unless it's on that
specific `app`. Services themselves are cheap, stateless wrappers
constructed fresh per request; only the expensive resources they wrap
(`RunStore`'s connection pool, `NotificationDispatcher`,
`EvaluationPipeline`, `ReportBuilder`) are built once at startup. Tests
override any provider via `app.dependency_overrides[get_x] = lambda: fake`.

### Middleware

| Middleware | Concern |
|---|---|
| `RequestIDMiddleware` | Reads/generates `X-Request-ID`; echoes it on the response and every `ErrorResponse`. |
| `ObservabilityMiddleware` | Structured request logging + timing (`X-Process-Time`) + Prometheus metrics — one pass, one before/after timestamp. |
| `SecurityHeadersMiddleware` | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`. |
| `CORSMiddleware` / `GZipMiddleware` | Starlette's own, configured from `APISettings` — no reason to reimplement well-tested framework middleware. |

"Unhandled exception translation" (Part G) is deliberately *not* a custom
middleware: `veris.api.exceptions.handlers` registers a handler for the
bare `Exception` type, which FastAPI/Starlette attach to
`ServerErrorMiddleware` — the framework's own outermost safety net,
already wrapping every middleware above. A separate custom "catch
anything" middleware sitting inside that net would silently swallow
exceptions before `ServerErrorMiddleware` ever saw them, making the
registered handler unreachable — using the framework's own mechanism
avoids that exact class of bug.

### Error handling

Every error — a typed `APIError`, an internal Veris exception
(`RunNotFoundInStoreError`, `DuplicateRunError`, `BaselineNotFoundError`,
...), a pydantic validation failure, or a truly unexpected exception —
is mapped to the same `ErrorResponse` shape:

```json
{"error_code": "not_found", "message": "...", "details": {}, "request_id": "..."}
```

Unexpected exceptions are logged server-side with a full traceback
(`_LOGGER.exception`) and returned to the caller as a generic message —
a stack trace is never included in a response body.

### OpenAPI

`create_app()` sets `title`/`description`/`version` from `APISettings`,
declares `openapi_tags` with a description per resource, and pins
`generate_unique_id_function` to the route's function name so operation
ids stay stable (`list_runs`, not an autogenerated hash). Swagger UI
(`/docs`) and ReDoc (`/redoc`) are both enabled by default. Request
schemas carry worked examples via `json_schema_extra`.

### Observability

`GET /metrics` (unversioned, unauthenticated — the standard Prometheus
scrape path) exposes `veris_api_requests_total`,
`veris_api_request_duration_seconds`, `veris_api_requests_failed_total`,
and `veris_api_active_evaluations`, all bound to a per-app-instance
`CollectorRegistry` (not `prometheus_client`'s default global one) — so
creating a second app, as every test does, never raises "Duplicated
timeseries."

### Background tasks

| Trigger | Background task |
|---|---|
| `POST /evaluations` | Persist the run; pre-generate its HTML report. |
| `POST /notifications/test` | Dispatch the message through every configured channel. |
| `POST /pipeline/run` | Run the full evaluate/compare/persist/report/notify pipeline. |

Each responds immediately (`201`/`202`) with everything the caller needs
to poll for the result — `run_id`, or a pointer to `GET /runs`.

### Running locally

```bash
uv run uvicorn veris.api:create_app --factory --reload
# -> http://127.0.0.1:8000/docs
```

### Example requests

```bash
curl -X POST http://127.0.0.1:8000/api/v1/evaluations \
  -H "Content-Type: application/json" \
  -d '{"task_name": "email_classification", "model": "gpt-4o-mini",
       "provider": "mock", "metrics": ["accuracy", "latency", "cost"]}'
```

```json
{
  "run_id": "d400f32a-b83e-4b42-b4ab-86843e830ce5",
  "task_name": "email_classification",
  "total_records": 100,
  "successful_predictions": 100,
  "failed_predictions": 0,
  "metrics": [{"metric_name": "accuracy", "value": 0.91, "details": {}}],
  "started_at": "2026-01-01T00:00:00Z",
  "completed_at": "2026-01-01T00:00:01Z",
  "duration_seconds": 0.94
}
```

```bash
curl http://127.0.0.1:8000/api/v1/runs?task_name=email_classification&limit=10
```

```json
{"items": [{"run_id": "...", "task_name": "email_classification", "...": "..."}],
 "total": 1, "limit": 10, "offset": 0}
```

## Deployment and operations

Phase 12 turns Veris into a deployable system: a full Docker Compose
topology, a backend-agnostic background job system, a `Cache`
abstraction, expanded observability, release metadata, and a polished
CLI. None of it changes any engine from Phases 1-11 — every piece here
composes what already existed, the same additive pattern every earlier
phase followed.

### Docker Compose topology

```bash
make docker-build
make docker-up      # or: docker compose up
```

`docker-compose.yml` declares six services:

| Service      | Role                                                              |
|--------------|--------------------------------------------------------------------|
| `app`        | The FastAPI REST API (`veris serve`), port 8000                     |
| `worker`     | A background job `Worker` (`veris worker`), processing the job queue |
| `redis`      | Shared cache backend (`VERIS_CACHE_BACKEND=redis` in compose)         |
| `nginx`      | Reverse proxy in front of `app`, port 80 ([`deploy/nginx/nginx.conf`](deploy/nginx/nginx.conf)) |
| `prometheus` | Scrapes `app:8000/metrics` ([`deploy/prometheus/prometheus.yml`](deploy/prometheus/prometheus.yml)) |
| `grafana`    | Dashboards over Prometheus, port 3000, datasource auto-provisioned  |

`app`'s SQLite database and generated reports live on named volumes
(`veris-data`, `veris-reports`) shared with `worker`, so either process
can read what the other wrote. `app` and `redis` each define a
`healthcheck`; `worker` and `nginx` use `depends_on: condition:
service_healthy` so they only start once their dependencies can actually
serve traffic — real startup ordering, not just container-start ordering.
Every long-running service sets `restart: unless-stopped`; `app` and
`worker` additionally set `stop_grace_period: 30s` so in-flight requests
and jobs get a chance to finish before a `docker compose down` kills them
— combined with the FastAPI app's own lifespan shutdown hook (below),
that's graceful shutdown end to end.

### Graceful shutdown

`create_app()` (Phase 11) now registers a `lifespan` context manager: on
shutdown, it disposes the `SQLiteRunStore`'s underlying SQLAlchemy engine
(`Database.dispose()`), releasing pooled connections cleanly instead of
leaving them open until the process is killed.

### Background job system

[`src/veris/jobs/`](src/veris/jobs/) is a small, backend-agnostic job
queue: `Job` / `JobStatus` (pending → running → succeeded/failed),
`JobQueue` (a port — `InMemoryJobQueue` is the zero-config default),
`JobRunner` (a `job_type -> handler` registry), and `Worker` (dequeues
and executes jobs in a loop until `stop()` is called). Four handlers ship
built in — `evaluation`, `reporting`, `notification`, `drift` — each a
thin composition of the exact same engines the API and pipeline already
use (`EvaluationRunner`, `ReportBuilder`, `NotificationDispatcher`,
`DriftEngine`); nothing about evaluation, reporting, notification, or
drift detection is reimplemented for the job system.

```bash
uv run veris worker   # or: make worker
```

The `JobQueue` port is deliberately shaped so a future Celery/RQ/Dramatiq
backend could replace `InMemoryJobQueue` without `JobRunner`, `Worker`, or
any handler changing.

### Caching

[`src/veris/cache/`](src/veris/cache/) defines `Cache` (a port: `get` /
`set` / `delete` / `clear`, sync — every current caller is itself sync),
with `MemoryCache` (zero-config default) and `RedisCache` (shared,
cross-process) implementations. `create_default_cache()` picks a backend
the same way every other `create_default_*` factory resolves its
default: `CacheSettings.backend` wins if set, otherwise the active
runtime profile's suggestion applies. `RedisCache` treats every
`redis.RedisError` as a miss/no-op rather than propagating it — a Redis
outage degrades caching, never the caller's business logic.

Applied today to `ConfigService.get_config()` (`GET /api/v1/config`):
assembling the sanitized configuration snapshot is cheap but not free,
and it never changes mid-process, so a 30-second cache entry avoids
rebuilding it on every call — purely additive; passing no cache
reproduces the exact pre-Phase-12 behavior.

### Observability

Phase 11 already covers structured logs, Prometheus metrics,
request-correlation ids, and liveness/readiness. Phase 12 adds:

- **Tracing hooks** — [`veris.observability.tracing`](src/veris/observability/tracing.py):
  a `Tracer` port with a `LoggingTracer` default, logging each named
  span's duration and correlation id. `Worker` wraps every job execution
  in a span correlated by `job_id`.
- **Runtime diagnostics** — [`veris.observability.diagnostics`](src/veris/observability/diagnostics.py):
  `run_diagnostics()` checks Python version, settings, storage, and
  cache, each reported (never raised) as healthy/unhealthy — backs `veris doctor`.
- **Release metadata** — see below, extending `GET /api/v1/version`.

### Release management

[`src/veris/release.py`](src/veris/release.py) exposes `ReleaseInfo`:
package version, git SHA, build timestamp, schema version, migration
version. `git_sha`/`build_timestamp` are normally baked into the Docker
image at build time (`docker build --build-arg GIT_SHA=$(git rev-parse
--short HEAD) --build-arg BUILD_TIMESTAMP=$(date -u +%Y-%m-%dT%H:%M:%SZ)
...`, setting `VERIS_GIT_SHA`/`VERIS_BUILD_TIMESTAMP`); outside a
container, the git SHA is best-effort detected from the local checkout.
`GET /api/v1/version` reports all of it.

### CLI

Installed as the `veris` console script:

| Command          | Purpose                                              |
|-------------------|--------------------------------------------------------|
| `veris serve`     | Run the REST API with uvicorn                           |
| `veris evaluate`  | Run one evaluation task and print a summary              |
| `veris report`    | Generate the HTML report for a persisted run               |
| `veris migrate`   | Create/update the persistent storage schema                 |
| `veris config`    | Print the sanitized runtime configuration as JSON             |
| `veris worker`    | Run a background job worker until SIGINT/SIGTERM               |
| `veris version`   | Print release/build metadata as JSON                             |
| `veris doctor`    | Run runtime diagnostics; exits non-zero if any check fails        |

```bash
uv run veris evaluate --task-name email_classification --model gpt-4o-mini \
  --provider mock --metrics accuracy,latency --prompt-version v1
uv run veris doctor
```

## Veris Studio (Frontend)

`frontend/` is a standalone Next.js 15 (App Router) + React 19 + TypeScript
product that talks to `veris.api` over HTTP. See
[Veris Studio Frontend](docs/architecture/frontend-platform.md) for the full
layered-architecture diagram; the summary:

```
frontend/src/
├── app/                    # Next.js App Router
│   ├── (marketing)/            # Public landing page — no auth, no API calls
│   ├── (app)/                    # Protected app shell (sidebar, topbar, ⌘K)
│   │   ├── dashboard/                # Executive dashboard: KPIs, trends, activity
│   │   ├── runs/[runId]/               # GitHub-Actions-style run explorer
│   │   ├── regressions/[comparisonId]/   # Flagship: side-by-side output diffing
│   │   ├── prompts/[version]/              # Prompt version browser + diff
│   │   ├── datasets/                         # Golden dataset explorer (virtualized)
│   │   ├── reports/[runId]/                    # HTML report preview/fullscreen/download
│   │   ├── notifications/                        # Regression-driven alert timeline
│   │   └── settings/                               # Config, API key, diagnostics
│   ├── not-found.tsx / error.tsx                    # 404 / 500 pages
│   └── icon.svg                                       # Favicon
├── components/
│   ├── ui/                 # shadcn/ui primitives
│   ├── design-system/      # MetricCard, DataTable, StatusBadge, CommandPalette, ...
│   ├── charts/             # PlotlyChart wrapper + trend/comparison charts
│   ├── diff/               # TextDiff — word-level output diffing
│   └── landing/            # Hero, Features, Testimonials, FAQ, Footer
├── hooks/                  # TanStack Query hooks (useRuns, useRegressions, ...)
├── services/               # Typed API clients — the only place fetch() is called
├── lib/                    # format.ts, metrics.ts, constants.ts, utils.ts
├── providers/              # QueryProvider, ThemeProvider, AuthProvider
├── types/api.ts            # TypeScript mirrors of every API schema
└── styles/brand.css        # Brand tokens, gradients, glassmorphism utilities
```

### Design system

Built on **shadcn/ui** + **Tailwind CSS v4**, with a violet/sky brand
gradient (`--brand` tokens in `styles/brand.css`), **Framer Motion** page
transitions and micro-animations, **next-themes** for dark/light/system
(persisted), **cmdk** for the ⌘K command palette, **Sonner** for toasts,
and **Plotly** (`react-plotly.js`) for every interactive chart — the same
charting library `veris.reporting`'s HTML reports already use.

### Running locally

```bash
cd frontend
npm install
cp .env.example .env.local   # NEXT_PUBLIC_API_BASE_URL, NEXT_PUBLIC_DEMO_MODE
npm run dev                  # requires `veris serve` running separately
```

```bash
cd frontend
npm run lint        # ESLint (next/core-web-vitals + next/typescript)
npm run type-check  # tsc --noEmit
npm run test        # Vitest + Testing Library
npm run build       # Production build
```

### Demo Mode

**No OpenAI/Anthropic API key or network access is required.** From the
repository root:

```bash
make demo-seed   # generates demo/veris.db + demo/reports/*.html via the mock provider
make demo        # serves the API against that demo database
```

Then, in another terminal:

```bash
make frontend-install
make frontend-dev   # NEXT_PUBLIC_DEMO_MODE=true — shows the "simulated data" banner
```

`scripts/seed_demo_data.py` runs the real, unchanged `EvaluationPipeline`
(Phase 10) four times against the mock LLM provider and the real,
committed `prompts/`/`golden_dataset/` — two runs on prompt `v1`, one on
`v2` — producing genuine (not scripted) regression comparisons: whatever
the deterministic mock provider's prompt-seeded output actually differs
on between versions is what gets flagged. `demo/veris.db` and
`demo/reports/*.html` are committed to the repository so a fresh clone is
immediately browsable.

## Tooling

| Tool    | Purpose                          |
|---------|-----------------------------------|
| ruff    | Linting + import sorting          |
| black   | Code formatting                   |
| mypy    | Static type checking (strict)     |
| pytest  | Testing, with coverage reporting  |

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs linting and tests on
every push and pull request to `main`. Four additional workflows
(`evaluate.yml`, `report.yml`, `nightly.yml`, `release.yml`) drive the
evaluation pipeline itself — see
[CI/CD integration and SCM platform](#cicd-integration-and-scm-platform)
above. See [Deployment and operations](#deployment-and-operations) above
for how a built image is actually deployed (Docker Compose, background
workers, caching, CLI, observability).
