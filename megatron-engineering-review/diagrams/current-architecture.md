# Current architecture

At commit `ce6fecb`. Solid arrows are calls or data movement. Dotted arrows are initialization or refresh dependencies, executed inline in the current process.

```mermaid
flowchart TB
  UI["Browser · mapping, tasks, memory, training"] --> API["FastAPI · 22 routes"]
  subgraph Process["One application process"]
    API --> P["CSV reader and pandas profiler"]
    API --> D["Sequential decision pipeline"]
    API --> R["Review sessions in a dictionary"]
    API --> I["Import and compare"]
    I --> D
    API --> M["Memory commands"]
    I --> M
    R --> M
    D --> H["Grouped pandas memory"]
    D --> V["FAISS flat L2 memory search"]
    D --> T["Target cosine search"]
    D --> L["Selector, cache and local quota"]
    E["Local sentence encoders"] --> V
    E --> T
    M -.-> H
    M -.-> V
  end
  J["Target schema JSON"] -.-> T
  J -.-> D
  DB[("MongoDB · active and disabled memory")] -.-> H
  DB -.-> V
  M --> DB
  M --> A[("Partial audit history")]
  API --> S[("MongoDB · saved tasks")]
  L --> O["OpenRouter when configured"]
```

The browser bridges profiling and mapping. Live sessions and saved tasks have different lifetimes. The model library executes locally after artifact acquisition. See [02](../02-current-architecture.md).
