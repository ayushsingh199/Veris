# Veris — Model Regression Detection System

A production-quality **Model Regression Detection System**.

> **Status:** Phase 4 — multi-provider LLM architecture and golden dataset.
> Phase 1 laid down project infrastructure; Phase 2 added versioned prompt
> storage; Phase 3 added an LLM abstraction and `CustomerSupportClassifier`;
> Phase 4 refactored the LLM layer into a provider registry/factory
> (OpenAI, Anthropic-stub, Mock) and added a ~100-record hand-curated
> golden dataset. No evaluation engine or regression detection logic
> exists yet.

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
│   └── llm/                          # LLM abstraction + email classifier
│       ├── base.py                     # LLMClient interface (port), CompletionRequest/Response
│       ├── registry.py                  # Provider name -> LLMClient class registry
│       ├── factory.py                    # LLMFactory (the only way to construct a provider)
│       ├── providers/                     # Provider implementations (self-registering)
│       │   ├── openai.py                    # OpenAIProvider (only file importing `openai`)
│       │   ├── mock.py                        # MockProvider (deterministic, zero deps)
│       │   └── anthropic.py                    # AnthropicProvider (registered scaffold)
│       ├── models.py                   # EmailInput, ClassificationResult, ClassificationSchema
│       ├── exceptions.py               # ProviderError, LLMTimeoutError, RetryLimitExceeded, ...
│       ├── config.py                    # LLMSettings (provider, model, retries, pricing, ...)
│       ├── pricing.py                    # ModelPricing, calculate_cost()
│       ├── tokenizer.py                   # Pre-flight token estimation (no external calls)
│       ├── retry.py                        # RetryPolicy (exponential backoff)
│       └── classifier.py                     # CustomerSupportClassifier (application service)
├── tests/                        # Test suite (mirrors src/ layout)
├── .github/workflows/ci.yml      # Lint + test CI pipeline
├── Dockerfile                     # Multi-stage, uv-based image
├── docker-compose.yml             # Local container orchestration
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

## Docker

```bash
make docker-build
make docker-up
```

## Tooling

| Tool    | Purpose                          |
|---------|-----------------------------------|
| ruff    | Linting + import sorting          |
| black   | Code formatting                   |
| mypy    | Static type checking (strict)     |
| pytest  | Testing, with coverage reporting  |

## CI

GitHub Actions (`.github/workflows/ci.yml`) runs linting and tests on
every push and pull request to `main`. Deployment is out of scope for
this phase.
