# Provider Architecture

`LLMFactory` is the only thing in Veris allowed to construct a provider.
Providers self-register into `registry.py` at import time — adding a new
vendor means adding a file, not editing the factory or the registry.

```mermaid
flowchart LR
    SETTINGS["LLMSettings.provider<br/>(env: VERIS_LLM_PROVIDER)"] --> FACTORY
    CALLER["CustomerSupportClassifier /<br/>EvaluationRunner"] -->|"never imports a provider directly"| FACTORY["LLMFactory.create(name)"]
    FACTORY --> REGISTRY["registry.get_provider_class(name)"]
    REGISTRY -.->|"self-registered on import"| OPENAI
    REGISTRY -.->|"self-registered on import"| MOCK
    REGISTRY -.->|"self-registered on import"| ANTHROPIC

    subgraph Providers["providers/ — each implements LLMClient"]
        OPENAI["OpenAIProvider<br/>(only file importing openai)"]
        MOCK["MockProvider<br/>(deterministic, zero deps,<br/>default provider)"]
        ANTHROPIC["AnthropicProvider<br/>(registered scaffold;<br/>complete() raises NotImplementedError)"]
    end

    FACTORY --> INSTANCE["LLMClient instance"]
    OPENAI -.-> INSTANCE
    MOCK -.-> INSTANCE
    ANTHROPIC -.-> INSTANCE

    classDef port fill:#fff4e5,stroke:#c98a1f
    class REGISTRY,FACTORY port
```

**Why `MockProvider` is the default:** `LLMSettings.provider` defaults to
`"mock"`, so `create_default_classifier()` / `EvaluationRunner()` work with
zero configuration — no API key, no network, no cost — until someone
explicitly opts into `provider="openai"`. Every test in this repository
runs against `MockProvider` or a hand-written test double; none call a
real API.
