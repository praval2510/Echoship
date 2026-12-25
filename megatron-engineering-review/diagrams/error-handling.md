# Proposed failure handling

```mermaid
flowchart TD
  A["Request"] --> B{"Authorized, valid and within size limits?"}
  B -->|No| C["Typed 4xx and no side effects"]
  B -->|Yes| D{"Verified catalogue and durable review available?"}
  D -->|No| E["503 for authoritative work"]
  D -->|Yes| F{"Fresh scoped memory?"}
  F -->|No| G["Bypass memory and schedule refresh"]
  F -->|Yes| H["Retrieve with provenance"]
  G --> H
  H --> I{"External call useful and permitted?"}
  I -->|No| J["Local proposal or explicit abstention"]
  I -->|Yes| K["Reserve attempt and call provider"]
  K -->|Transient failure| L{"Time, budget and breaker permit retry?"}
  L -->|Yes| M["Bounded jittered delay"]
  M --> K
  L -->|No| N["Degraded review with reason"]
  K -->|Permanent failure| N
  K -->|Response| O{"Valid action, ID and evidence?"}
  O -->|No| N
  O -->|Yes| P["Apply independent decision policy"]
  P --> R["Review and obligation check"]
  J --> R
  N --> R
  R -->|Unresolved| S["Keep draft and show blockers"]
  R -->|Resolved| T["Commit with version and operation key"]
  T -->|Conflict| S
  T -->|Unknown outcome| V["Read committed result by key before retry"]
  T -->|Committed| W["Return immutable result"]
  V -->|Found| W
  V -->|Confirmed absent| T
```

No response is treated as successful until its durable state is known. Retry paths share a finite deadline. Unknown database outcomes that cannot be reconciled remain pending. See [08](../08-security-and-reliability.md).
