# Proposed evaluation and release pipeline

```mermaid
flowchart TD
  A["Synthetic and permissioned files"] --> B["Independent annotation and adjudication"]
  B --> C["Group by template, tenant and time"]
  C --> D["Development and regression cases"]
  C --> E["Calibration partition"]
  C --> F["Locked test partition"]
  D --> G["Compare lexical, dense, fusion and memory"]
  G --> H["Compare selectors on identical offered IDs"]
  H --> I["Choose one challenger and freeze settings"]
  E --> J["Choose route thresholds and freeze policy"]
  I --> J
  J --> K["Read-only paired replay"]
  F --> K
  M["Frozen catalogue, scoped memory and provider manifest"] --> K
  K --> N["Recall, correctness, risk, coverage and grounding"]
  K --> O["Latency, spend, recovery and reviewer effort"]
  N --> P{"Safety, evidence and budget gates met?"}
  O --> P
  P -->|No or inconclusive| Q["Retain safe incumbent or review-only mode"]
  P -->|Yes| R["Shadow, audit and approve release"]
  R --> S["Monitor independent review outcomes"]
  S --> T["Redact and adjudicate new failures"]
  T --> D
```

The scorer has no path to serving writes. A held-out example used to tune a fix must be retired to development and replaced before a new generalization claim. See [06](../06-evaluation-framework.md) and [14](../14-benchmarking-strategy.md).
