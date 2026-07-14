# Veris Architecture

Diagrams covering the system as of Phase 13. Rendered natively by GitHub —
no external tooling required.

1. [Overall Architecture](overall-architecture.md) — how the eleven subsystems (`prompts`, `golden_dataset`, `llm`, `evaluation`, `regression`, `storage`, `reporting`, `notifications`, `pipeline`, `api`) fit together, phase by phase.
2. [Evaluation Pipeline](evaluation-pipeline.md) — what happens inside `EvaluationRunner.run()`.
3. [Provider Architecture](provider-architecture.md) — how `LLMFactory` and the provider registry keep the LLM layer vendor-agnostic.
4. [Regression Engine](regression-engine.md) — how `RegressionEngine.compare()` resolves a baseline, diffs two runs, and evaluates rules.
5. [Repository Pattern](repository-pattern.md) — the port/adapter pattern used consistently across every subsystem.
6. [Persistent Storage](persistent-storage.md) — `RunStore`, its SQLite backend, and how `save_run` stays a single transaction.
7. [Reporting Layer](reporting-layer.md) — the ViewModel pipeline, the chart pipeline, and how standalone HTML gets generated.
8. [Notification Platform](notification-platform.md) — the alert lifecycle, the drift detection pipeline, and how deduplication/digesting prevent alert spam.
9. [CI/CD Integration and SCM Platform](pipeline-platform.md) — the pipeline flow, SCM abstraction, GitHub workflow, and PR lifecycle.
10. [FastAPI Service Layer and REST API](api-platform.md) — the API architecture, HTTP request lifecycle, dependency injection, and middleware pipeline.
11. [Production Deployment and Operations Platform](deployment-platform.md) — the Docker Compose topology, the background job system, caching, and startup/graceful-shutdown lifecycle.
12. [Veris Studio Frontend](frontend-platform.md) — the Next.js layered architecture, the API client layer, the design system, and why it's scalable.
