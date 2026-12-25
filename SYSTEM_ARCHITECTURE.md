# Megatron v2 architecture

The application is a modular FastAPI service with same-origin static assets. MongoDB holds durable state. There is one active provider per application instance. A model call is optional and isolated from approval and persistence.

```mermaid
flowchart TD
  UI[Browser] --> API[Scoped API]
  API --> S[Immutable schema version]
  API --> P[Positional source profile]
  API --> R[Template rule snapshot]
  S --> D[Exact and alias checks]
  P --> D
  R --> D
  D -->|Unresolved| H[Lexical and optional dense retrieval]
  H --> F[Reciprocal rank fusion]
  F -->|Authorized| L[Provider adapter]
  L --> V[Local selection validation]
  V --> Q[Durable draft]
  D -->|Exact or conflict| Q
  F -->|Local| Q
  Q --> A[Explicit reviewer actions]
  A --> O[Required field checks]
  O --> E[Immutable export]
  O -->|Learning enabled| M[Idempotent promotion]
  I[Reviewed training diff] --> M
  M --> R
```

## Contracts

- `backend/main.py` composes the server, identity guard, bounded mapping capacity and MongoDB lifecycle. Ordinary sync handlers run in FastAPI's thread pool. Two mapping jobs per process are admitted concurrently. The browser never posts an authoritative proposal.
- `backend/services/ingestion.py` and `profiler.py` validate bounded uploads and preserve positional identity. Uploaded source values are transient. The stored profile includes aggregate statistics. Source headers, imported names and schema metadata are stored and may be sensitive.
- `target_schema.py` normalizes names for lookup and validates metadata. A version has a content digest and unique workspace/name/version key. Only the optional example loader translates legacy healthcare-specific markers. Category and type are metadata, not hard validation of cell contents.
- `decision.py` uses exact name/alias checks and approved scoped rules first. Conflicts defer to review. For remaining sources, RapidFuzz lexical and memory results plus optional normalized FAISS inner-product retrieval are merged by reciprocal rank with constant 60. The top five carry per-channel rank and score. Fuzzy proposals use a provisional score and gap threshold. These scores are never approval probabilities.
- `vector_store.py` caches up to four target indexes in process, keyed by workspace, schema ID and digest. Memory uses exact and fuzzy rules without a global vector pool. The local model is loaded once when configured. Query encoding is batched for unresolved sources.
- `llm_service.py` owns the versioned instructions, bounded metadata packet, call count and deadline, duplicate-key detection, strict response schema and ID membership check. Invalid responses do not substitute another target. TLS is verified. Each provider error stops additional calls for that file. There is no automatic retry, shared quota, paid fallback or unvalidated response cache. The deadline bounds admission and response acceptance. HTTP phase timeouts are not a hard wall-clock cancellation mechanism.
- `review.py` enforces explicit approve, correct or omit decisions. Exact proposals also require a reviewer. Named drafts survive restarts. Finalization uses optimistic concurrency and a digest for safe replay. The CSV contains one-based source positions, quoted cells and separately labeled exceptions. A leading apostrophe protects risky spreadsheet prefixes and changes those exported strings. The original names remain available in the review.
- `training.py` checks target membership and quarantines conflicting labels before any promotion. `memory.py` stores one versioned event log per schema ID and normalized template. A replacement and its history are one conditional MongoDB document write. A 12 MiB guard bounds each log. High-volume deployments need archiving or transactional partitions.

## Adding an adapter

Implement `Provider.complete(system, data, timeout) -> Completion` and a public `name` in [providers.py](backend/services/providers.py). The server can receive a custom provider directly with `create_app(settings, db, provider=...)`. For environment-based configuration add a factory accepting `Settings` and the shared HTTPX client to `ADAPTERS`. Keep model-specific payload and response processing inside the adapter. API keys must stay out of logs and prompts. Return usage only when known, preserve the served model identifier, and reject truncated or refused responses.

The adapter returns raw selection JSON as text. A successful example is `{"action":"select","candidate_id":"C1","reason":"name_match"}`. Abstention is `{"action":"abstain","candidate_id":null,"reason":"ambiguous"}`. The domain validator owns the candidate set. A valid ID and supported reason type do not prove semantic correctness. Add mock wire tests in [tests/test_providers.py](tests/test_providers.py).

## API map

All paths below are relative to `/api`. Use a bearer token when access keys are configured. Schema IDs are opaque and refer to one immutable version. The generated OpenAPI contract is available at `/openapi.json`.

| Operations | Routes |
|---|---|
| Bootstrap and workspace management | GET `/bootstrap`, POST `/workspaces`, PUT `/workspaces/{id}/model-permission` |
| Register and list versions | POST or GET `/workspaces/{id}/schemas`, GET `/schemas/{schema_id}` |
| Profile or create a draft | POST `/schemas/{schema_id}/profile` or `/runs` under the schema |
| Save and finalize | GET, PUT or DELETE `/schemas/{schema_id}/runs/{run_id}`. PUT with `?final=true` finalizes |
| Learning and export | POST `.../runs/{run_id}/learn` and GET `.../runs/{run_id}/export` |
| Templates and rules | GET or PUT `/schemas/{schema_id}/memory`, GET `/schemas/{schema_id}/runs` with template filter |
| Training | POST `/schemas/{schema_id}/training` and POST `.../training/{preview_id}/commit` |

A draft records the memory revision used for suggestions. A stale rule revision blocks learning until reconciled. Finalization and learning are separate durable steps. A failed promotion leaves a pending marker and a downloadable finalized document. Retrying a committed operation cannot duplicate its rule event.

## Operational boundaries

Run statistics include route counts, duration, provider attempts, usage when present and model outcomes. OpenTelemetry spans cover runs, dense retrieval and selection. An exporter is not configured by default. Structured completion records omit raw rows and prompts. No accuracy or payment dashboard is implied. Limit logs and database access to authorized operators.

The current build targets a local, single-instance workflow. Workspace keys are broad within one workspace. No hosted identity service, per-person permissions, background import queue, cross-worker spend ledger, model fine-tuning, empirical calibration, or production-scale benchmarks are included. The offline [evaluation](evaluation/run.py) is deliberately separate from database writes.
