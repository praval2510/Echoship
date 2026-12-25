# 10 · Proposed architecture

**Keep a modular FastAPI application, the browser UI, MongoDB and local retrieval.** Replace the decision and review contracts incrementally. The repository offers no load or team evidence for separate microservices. Most correctness failures occur between modules and would cross network boundaries unchanged in a rewrite.

[Proposed system](diagrams/proposed-architecture.md) · [Failure policy](diagrams/error-handling.md) · [Proposed decisions](15-architecture-decision-records.md)

## Boundaries inside one deployable

| Module | Owns | Must never do |
|---|---|---|
| HTTP and identity | Authentication, scoped principal, request limits, API versions, typed failures | Accept tenant or reviewer authority from a posted field |
| Ingestion and catalogue | Positional column IDs, sample policy, immutable schema manifest, obligation rule interpretation | Rewrite schema in a request or fabricate a source for an obligation |
| Retrieval | Scoped aliases, lexical ranking, vector adapters, evidence records, stable candidate IDs | Return inactive, foreign or unresolved fields |
| Selector | Versioned prompt renderer, outbound policy, model adapter, budget, structured parsing | Write memory, select hidden IDs or issue tool calls |
| Decision policy | Conflict checks, abstention, score provenance, automation eligibility and file-level constraints | Treat a model confidence as evidence of correctness |
| Review and export | Durable state transitions, final obligation checks, explicit action audit and reproducible crosswalk | Infer approval from a missing action |
| Memory and imports | Validated promotion, version conflicts, soft retirement, audit, snapshot publication | Treat evaluation or an unapproved import as training permission |
| Evaluation and telemetry | Read-only replay, release comparison, sanitized spans and accounting | Export raw prompts by default or update serving memory |

Use ordinary typed functions for pure decisions. Define small replaceable interfaces at I/O boundaries only, such as a catalogue reader, scoped memory reader, model selector, clock and review repository. Inject them at application startup. A fake clock and deterministic selector should exercise error paths without importing model clients. A framework for multi-agent planning adds no useful authority here.

## Proposed request and state lifecycle

1. Migrate the UI to a versioned create-run endpoint accepting the file and template context. The server validates the actor, profiles once and stores the decision bundle with its revisions. Return a run ID, ordinal-based columns, candidates, policy states and separate obligations. Retain preview/profile utilities. Existing profile-based mapping may remain a suggestion API, but client-posted results cannot become authoritative review records.
2. For each source, check unique schema and scoped approved alias hits together. Conflicts go to review. Retrieve candidates for unresolved rows in batches. Record component ranks and apply the presentation budget. Send only authorized ambiguous cases to the model. Preserve input order.
3. Start with **review required** for all proposed choices. Later allow an eligible, independently validated route to mark its own decisions auto-accepted. Display policy reason, evidence, competing entities and slot differences. A reviewer can override, explicitly leave unmapped or request more context.
4. Store edits by review ID, expected version and row ID. Keep named snapshots as views of that review. Resume restores the original evidence and actions. A stale schema or withdrawn rule forces revalidation, with differences visible.
5. Finalize with an operation key and expected version. Evaluate all obligations **after** changes, flag collisions and disallow unresolved decisions. Return either structured blockers or a committed result. Replaying the same key and body returns the same result. A different body under that key conflicts.
6. Preserve download and correction-based adaptation. Keep review evidence separate from permission to promote a rule. A steward's verified correction can take effect at commit. Other feedback goes to a pending queue. Quarantine conflicts. Publish a new scoped snapshot after commit.

| State | Valid next actions | Invariant |
|---|---|---|
| Proposed / needs context | Accept, correct, explicitly omit, supply context | Reviewer sees the original suggestion and evidence |
| Accepted / corrected / omitted | Revise until finalization, with version check | An omitted row cannot satisfy an obligation or teach memory |
| Draft / saved | Resume, save, cancel, request finalization | Cancel has server semantics. Expiry policy is visible |
| Finalized | Download or create a new revision | Immutable output and provenance. No silent edit through task status |
| Expired / cancelled | New authorized run | No stale writes or reactivation by old session ID |

## Persistence and consistency

- **Review** holds tenant, owner, version, schema/policy and memory revisions, bounded column decisions, obligations, action history references and immutable final artifact identity. Index `(tenant, owner, updated_at, id)` for cursor pages. Project summary fields only. Move large traces outside the document and enforce document size limits.
- **Memory rule** uses a scoped key `(tenant, schema_version, template, source_key, context_key)`, target ID, provenance, status and revision. Where a single active rule is justified, use a [partial unique index](https://www.mongodb.com/docs/manual/core/index-partial/) filtered on active. Ambiguous aliases require multiple distinct contexts or review. Do not silently deduplicate existing disagreements.
- **Audit and idempotency** include actor, operation, tenant, before/after references, UTC timestamp, payload digest and result. Enforce unique `(tenant, operation_id)`. Redact notes. If multiple documents must change together use a supported replica-set transaction and retry according to driver semantics. [MongoDB atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) explains why unordered bulk writes alone cannot guarantee this.
- **Standalone alternative** atomically commit one review with immutable pending promotion events. Materialize scoped rules idempotently and expose pending status until acknowledged. For manual changes, use one versioned rule aggregate per key. Do not promise cross-document all-or-nothing bulk semantics in this mode.
- **Snapshots** contain matching exact maps, vectors, ID map, schema digest and memory revision. Build out of path where needed, validate cardinality and publish as one reference. Capture a consistent snapshot for a run. Check latest authorized revision at retrieval and before egress/finalization. On stale or revoked data bypass and recompute, never fall back to foreign history.

## Deployment and rollout

Begin with one application process, same-origin static assets, a scoped MongoDB database, read-only pinned model files and an optional OTLP exporter. Use CPU until profiling justifies acceleration. Bound worker pools and HTTP concurrency. [FastAPI concurrency guidance](https://fastapi.tiangolo.com/async/) distinguishes framework-managed sync handlers from utility calls made directly inside async code. Do not add workers until budgets, drafts and revisions are shared or independently safe.

Build a small non-root image with pinned runtime and dependencies, explicit artifact verification and no embedded credentials. Mount temporary storage with a quota, use liveness/readiness and graceful shutdown, and test the same image with a local disposable database. Follow [FastAPI container guidance](https://fastapi.tiangolo.com/deployment/docker/) and [pip repeatable installations](https://pip.pypa.io/en/stable/topics/repeatable-installs/). If implementing transactions, exercise that topology in CI.

Inventory and back up legacy memory/tasks first. Dry-run normalized keys, conflicts, missing ownership and unknown targets. Require assignment or quarantine for unscoped data. Never make blank tenant global. Preserve original documents and reconcile counts. Backfill only new versioned records. Shadow local suggestions without additional external calls or writes, compare on frozen fixtures, then switch a synthetic workspace first. Retain read adapters through a rollback window. Disable new automation on rollback, retain edits and replay only verified events. Rehearse restore before cutover.

## Compatibility promise

Keep CSV upload/preview, profiling, mapping, review, save/resume, memory CRUD, feedback, history, stats, training-file comparison/import and CSV export. Keep no-key mode. For legacy Excel, test the appropriate engine as described in [pandas read_excel](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html). Intentional behavior changes are removal of public in-place normalization, suppression of implicit approvals, scoped data access and explicit promotion. Each closes a documented correctness or privacy gap.
