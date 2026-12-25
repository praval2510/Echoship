# Proposed architecture

```mermaid
flowchart TB
  U["Browser · review and stewardship"] --> A["Identity, scoped authorization and input limits"]
  subgraph App["One modular application"]
    A --> R["Run and review service"]
    A --> I["Staged imports and memory commands"]
    R --> P["Ordinal profiles and obligation rules"]
    P --> H["Exact and scoped hybrid retrieval"]
    H --> G{"Evidence, policy and budget allow a call?"}
    G -->|Yes| L["Bounded selector adapter"]
    G -->|No| D["Decision policy and abstention"]
    L --> V["Strict ID and evidence validation"]
    V --> D
    D --> W["Durable review and final checks"]
    W --> F["Versioned export"]
    W -->|Authorized promotion| I
    I --> B["Revisioned snapshot publisher"]
    B --> H
  end
  S["Read-only catalogue and pinned encoder"] --> P
  S --> H
  L <-->|Approved metadata only| O["Allowed model provider"]
  W <--> M[("MongoDB · scoped reviews, rules and audit")]
  I <--> M
  M --> B
  R -.-> T["Redacted spans and usage ledger"]
  L -.-> T
  W -.-> T
  F --> U
```

The local path remains usable without an LLM. Validation failures lead to review. The model cannot call business operations. Separate compute workers and shared caches are conditional future options. See [10](../10-proposed-architecture.md).
