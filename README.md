# Veris — Model Regression Detection System

A production-quality **Model Regression Detection System**.

> **Status:** Phase 3 — LLM client and email classifier. Phase 1 laid down
> project infrastructure; Phase 2 added versioned prompt storage; Phase 3
> adds a provider-agnostic LLM abstraction and a `CustomerSupportClassifier`
> built on it. No evaluation engine, golden dataset, or regression
> detection logic exists yet.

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
│   └── llm/                          # LLM abstraction + email classifier
│       ├── models.py                   # EmailInput, ClassificationResult, ClassificationSchema
│       ├── exceptions.py               # ProviderError, LLMTimeoutError, RetryLimitExceeded, ...
│       ├── client.py                    # LLMClient interface (port), CompletionRequest/Response
│       ├── config.py                    # LLMSettings (model, retries, temperature, pricing, ...)
│       ├── pricing.py                    # ModelPricing, calculate_cost()
│       ├── tokenizer.py                   # Pre-flight token estimation (no external calls)
│       ├── retry.py                        # RetryPolicy (exponential backoff)
│       ├── openai_client.py                 # OpenAIClient (adapter; only file importing `openai`)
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
is deliberately reusable — nothing in `client.py`, `retry.py`,
`pricing.py`, or `tokenizer.py` knows what "email classification" is.

### Why the abstraction layer exists

Every piece of business logic (`classifier.py`, and any future evaluation
task) depends on the abstract `LLMClient` interface, never on the `openai`
package. This buys three things:

1. **Testability** — unit tests mock `LLMClient`/the SDK call site directly;
   nothing in the test suite makes a real network call.
2. **Swappability** — a new provider is a new adapter, not a rewrite.
3. **Reuse** — a future evaluation harness, golden-dataset runner, or other
   LLM-backed feature calls `LLMClient.complete()` with its own
   `response_schema`; it does not need its own retry/timeout/cost logic.

```
CustomerSupportClassifier  →  LLMClient (interface)  ←  OpenAIClient
   (composes PromptLoader        (async complete():         (only file that imports
    + LLMClient, builds           CompletionRequest →        `openai`; translates SDK
    few-shot prompt, adds          CompletionResponse)        exceptions to typed ones,
    provenance + cost)                                        applies RetryPolicy)
```

| Component | Responsibility |
|---|---|
| `LLMClient` | Abstract port: `async complete(CompletionRequest) -> CompletionResponse`. The only thing application code depends on. |
| `CompletionRequest` / `CompletionResponse` | Provider-agnostic frozen dataclasses (internal transfer objects, not validated external input). |
| `OpenAIClient` | Adapter using the official OpenAI SDK's structured-output API (`chat.completions.parse`). Translates every raw SDK exception into a typed one. |
| `RetryPolicy` | Generic exponential-backoff retry, injected with a provider-specific allowlist of retryable exception types. Doesn't know what "OpenAI" or "timeout" means. |
| `ModelPricing` / `calculate_cost()` | Pure cost function; prices always come from `LLMSettings`, never hardcoded in client/classifier code. |
| `ApproximateTokenizer` | Dependency-free, pre-flight token estimate (logging only) — real token counts always come from the provider's `usage` response. |
| `CustomerSupportClassifier` | The only component that knows about email classification. Composes `LLMClient` + `PromptLoader` via constructor injection. |

### How to swap providers

Write a new adapter implementing `LLMClient`:

```python
class AnthropicClient(LLMClient):
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        ...  # translate request -> Anthropic SDK call, map exceptions, return CompletionResponse
```

Then construct `CustomerSupportClassifier(llm_client=AnthropicClient(...), ...)`
instead of `OpenAIClient(...)`. Nothing in `classifier.py`, `models.py`, or
any test that mocks `LLMClient` needs to change.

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
vars: `MODEL_NAME`, `TEMPERATURE`, `MAX_TOKENS`, `TIMEOUT_SECONDS`,
`MAX_RETRIES`, `BASE_BACKOFF_SECONDS`, `PROMPT_VERSION` (unset = latest),
`PRICING_INPUT_PER_1K`, `PRICING_OUTPUT_PER_1K`. The OpenAI API key itself
is read from the SDK's own `OPENAI_API_KEY` environment variable, not a
`VERIS_LLM_` var, since it's a third-party credential rather than
application config.

### Error handling

`ProviderError`, `LLMTimeoutError`, `RetryLimitExceeded`, and
`InvalidLLMResponse` (`src/veris/llm/exceptions.py`) are the only
exceptions that cross the `LLMClient` boundary — raw `openai.*` exceptions
never do. Timeouts, rate limits, connection errors, and 5xx responses are
retried with exponential backoff; everything else (bad requests, auth
failures, and any response that fails schema validation) fails immediately
without retrying.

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
