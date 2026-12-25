# 15 · Architecture decision records

All records are **proposed** on 20 December 2026. None authorizes implementation. Review the linked finding and the comparable alternatives in [11](11-technology-tradeoffs.md) before changing status.

## ADR 01 · Keep one deployable with explicit boundaries

**Context.** F12, F15 and F19 show shared mutable state and blocking dependencies. There is no measured scale requiring separate services.

**Decision.** Keep FastAPI and browser screens. Separate pure ranking, policy and state transitions from MongoDB, HTTP and encoder adapters. Use one bounded worker initially.

**Consequences.** Cheap local deployment and easy replay. A process failure still affects all routes. Add a durable import worker when measured queueing disrupts interactive work despite isolation. Reconsider services only with independent scaling or ownership needs.

## ADR 02 · Make review authority durable and scoped

**Context.** F03–F05 and F12 show that client-provided decisions, default approval and split state can create invalid artifacts.

**Decision.** Store a versioned server run with positional row IDs, authorized owner, separate obligations and immutable finalization result. Require explicit resolution and a scoped operation key. Migrate legacy drafts through revalidation.

**Consequences.** Additional writes and migration work buy retry safety and restart recovery. Reject UI-only guards and sticky sessions. Revisit storage layout if measured document or pagination limits are reached.

## ADR 03 · Treat past decisions as governed data

**Context.** F03, F11, F19 and F21 show unscoped retrieval, additive corrections and incomplete audit.

**Decision.** Keep MongoDB. Validate, stage and approve scoped rules. Use transactions when available or explicitly pending idempotent projections for standalone deployments. Publish revisioned scoped snapshots and bypass stale memory.

**Consequences.** Reuse may initially decline. Conflicts become visible. Separate per-tenant storage remains an option for stricter isolation. Do not make a global pool from customer labels. Any future shared dictionary requires independent authorization and provenance.

## ADR 04 · Compare exact local retrieval before changing infrastructure

**Context.** F13, F14 and F24 concern data fidelity, score fusion and repeated schema families. There are 1,995 canonical targets.

**Decision.** Use exact dictionaries, a lexical baseline and normalized local vector search. Retain FAISS as an adapter where measured useful. Preserve ordinals and candidate provenance. Benchmark fusion before selecting a default.

**Consequences.** Exact search is explainable and avoids another service. It scales linearly with corpus size. Reconsider approximate search only when measured exact search exceeds the latency or memory envelope at acceptable recall.

## ADR 05 · Restrict the language model to an optional selector

**Context.** F06, F07 and F10 show that a fluent, high-scoring answer can be unrelated to the emitted field.

**Decision.** One constrained selection or abstention, local evidence checks, no tools and no authority to approve. Remove self-rated certainty from approval. Prefer a safe local result over unapproved provider failover.

**Consequences.** More visible review work is possible. A model must beat the same shortlist without generation. Deactivate it when lift or authorization is absent. Additional models require their own quality, retention and cost checks.

## ADR 06 · Make resource budgets part of the interface

**Context.** F09 and F15–F17 show full-file work, sequential waits and a prompt-only cache.

**Decision.** Limit ingress, expansion, tokens, attempts, concurrency and elapsed time. Cache only validated versioned decisions when their measured value warrants it. Surface partial reviewable results.

**Consequences.** Some files require more review or a resumable import. A shared ledger is a prerequisite for multiple replicas sharing one budget. An unlimited retry loop or an unconditional shared cache is rejected.

## ADR 07 · Keep evaluation isolated from learning

**Context.** F18 and F21 show import agreement and future memory mutation in one workflow.

**Decision.** Freeze read-only grouped datasets, snapshots and manifests. Compare local and model-assisted paths under equivalent evidence. Use human adjudication for labels and deterministic canonical-ID checks for scoring.

**Consequences.** The honest first result may be insufficient evidence for automation. Reserve a judge for audited explanation studies. Revisit thresholds when error costs or traffic mix change, with a new locked evaluation.

## ADR 08 · Operate with redacted evidence and reproducible releases

**Context.** F01, F02, F08, F20, F22 and F23 expose trust and reproducibility gaps.

**Decision.** Require verified transport, safe output boundaries, inert configuration, versioned locked builds, sanitized OpenTelemetry and a separate durable audit ledger. Publish synthetic benchmark artifacts with limits.

**Consequences.** Some debugging requires controlled reproduction instead of raw prompt inspection. Maintain bounded telemetry storage and a rollback bundle. Adopt an additional observability platform only if trace review time justifies its costs and data policy permits.
