# Current data flow and trust boundaries

```mermaid
sequenceDiagram
  participant U as Reviewer browser
  participant A as FastAPI
  participant D as Decision services
  participant P as OpenRouter
  participant M as MongoDB
  U->>A: Profile uploaded CSV
  A->>A: Decode entire file and sample first 50 rows
  A-->>U: Names and profile statistics
  U->>A: Map profiles and tenant name
  loop Each source column in order
    A->>D: Profile and tenant preference
    D->>D: Exact exits or retrieve and merge
    opt Routed to model with key and cache miss
      D->>P: Header, statistics, candidate text, historical examples
      P-->>D: Selection text and provider metadata
    end
    D-->>A: Selected target, score, status, candidates
  end
  A->>A: Append missing required placeholders
  A-->>U: Mapping response
  U->>A: Start review with copied decisions
  A-->>U: Process-local session ID
  opt Save and resume
    U->>A: Named snapshot with review actions
    A->>M: Insert saved task
    M-->>A: Task data on later read
    A-->>U: Stored snapshot
    U->>A: Reconstruct and start new session
  end
  U->>A: Submit actions then finalize
  opt Corrections exist
    A->>M: Append active memory rows
    M-->>A: Reload all active memory
    A->>A: Rebuild local indexes
  end
  A-->>U: Final rows
  U->>U: Join and download CSV
```

The normal model request contains no raw samples. The optional preview API returns samples to its caller. The separate import path reads CSV or Excel, creates artificial profiles, compares names and stores mismatches. See [02](../02-current-architecture.md) and [08](../08-security-and-reliability.md).
