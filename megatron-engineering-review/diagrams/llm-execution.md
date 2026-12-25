# Current LLM execution path

```mermaid
flowchart TD
  S["Profile"] --> A{"Normalized schema hit?"}
  A -->|Yes| E["Return score 0.95"]
  A -->|No| B{"Same-tenant exact hit with valid target?"}
  B -->|Yes| E
  B -->|No| C["Fuzzy lookup plus memory top 10 and schema top 10"]
  C --> D["Deduplicate by name and adjust scores"]
  D --> F{"Any candidates?"}
  F -->|No| G["Reject with no target"]
  F -->|Yes| H{"Best at most 0.95 or gap below 0.10?"}
  H -->|No| I["Use top candidate and score"]
  H -->|Yes| J["Build prompt and check configuration"]
  J -->|Unavailable| K["Use top candidate and score as fallback"]
  J -->|Configured| L{"Prompt cache hit?"}
  L -->|Yes| N["Parse content"]
  L -->|No| M["Quota, HTTP and retries"]
  M -->|HTTP JSON stored| N
  M -->|Failure| K
  N -->|Handled parse failure| K
  N -->|Unexpected type| X["Possible uncaught exception"]
  N -->|Parsed| O["Adjust self-score for agreement and margin"]
  O --> P{"Name matches merged candidate?"}
  P -->|Yes| Q["Use matching candidate"]
  P -->|No| R["Substitute rank one and retain model score"]
  K --> T["Combine with exact or fuzzy signal"]
  Q --> T
  R --> T
  E --> U["Threshold into auto, review or reject"]
  I --> U
  T --> U
```

The threshold classification and later export approval are separate. Even a reject can carry a selected target. See [04](../04-ai-engineering-audit.md) and [05](../05-hallucination-mitigation.md).
