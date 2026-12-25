# 12 · Approval-gated roadmap

This is a proposed plan. No application changes are included. Essential items block the corresponding release goal. Beneficial items improve usability or efficiency once the baseline is safe. Optional items are experiments that must earn their place.

## P0 · Critical correctness, security and reliability

**Estimated 23–42 focused engineer-days for all 13 findings.** Contain exposure immediately. The estimate covers the full set of controls, not the time needed to rotate a credential.

| Order | Work and classification | Exit evidence |
|---|---|---|
| 0A | **Essential** F01, F02. Owner-led credential response, verified transport, isolated fixtures and secret checks | Rotation and access review confirmed, inert setup, failed-certificate tests |
| 0B | **Essential** F03, F09, F10, F16. Close unscoped access, restrict administration, set request, provider and egress budgets | Two-tenant denial suite, no foreign examples, bounded upload and timeout tests |
| 0C | **Essential** F04–F07. First capture probes C–E as failing tests. Enforce server decisions, valid IDs, explicit review and obligations. Disable unproven auto-approval | No invalid or unresolved approved exports. Unknown markers surfaced. Review-only operation works offline |
| 0D | **Essential** F08, F11, F21. Safe rendering and exports, authoritative writes, audited retry behavior and staged imports | Browser-to-CSV round trip, failure-injected commit and replay-safe import |

**Smallest useful first PR after containment** would isolate the selector response contract and remove unknown-target substitution, with the two candidate fixture and malformed outputs. The next PR must close implicit approval in both the server and browser. Shipping the selector fix alone still permits incorrect exports. Disable vulnerable routes or restrict to synthetic local use during migration. Reject duplicate headers early until F13 provides preservation.

## P1 · Architecture and AI quality

**Estimated 14–24 days.** Depends on the P0 authority model. Establish a small frozen development corpus before changing rankers.

1. **Essential** F12 and F13. Move saved work and live review onto one versioned resource. Carry original source ordinals from parser to CSV. Demonstrate a restart, stale edit and two identically named columns.
2. **Essential** F14 and F19. Fix dtype binding, quarantine invalid rules, separate ranks, share the encoder and publish a coherent scoped snapshot. Compare lexical, dense and fused retrieval with fixed queries.
3. **Essential** F15. Bound blocking work and test cancellation, ordering and health responsiveness. **Beneficial** F17. Keep caching off until a replay demonstrates useful safe reuse. A disabled cache is an acceptable end state.

Exit with one synthetic workflow from upload through correction, restart, export, scoped reuse and revocation. Retain a safe lexical path if an optimization regresses results.

## P2 · Evaluation, observability and production readiness

**Estimated 11–19 days plus label collection.** Basic tests, redaction and attempt counters begin in P0. P2 operationalizes them.

- **Essential** F18. Freeze group manifests, score cold/warm/unseen tracks, report calibration support and compare against the strongest local baseline. A failed or inconclusive precision gate leaves automation off.
- **Essential** F22. Trace a corrected field, reconcile paid attempts and exercise the budget and stale-index alerts. **Beneficial** specialized OTLP visualization only after validating redaction.
- **Essential** F20. Lock dependencies and artifacts, test disposable MongoDB and offline browser journeys, rehearse migration, restore and rollback. Run lint, type checks, unit tests, fixture replay, secret/dependency scan and integration tests on changes. Build once, promote the same verified image to a synthetic staging environment, then require explicit release approval.

Exit with a versioned evidence bundle and repeatable deployment. Never use real provider keys in untrusted pull-request jobs. A controlled live model comparison is separate from deterministic CI.

## P3 · Advanced capabilities

**Optional, 4–8 days for F24's context experiment.** Fund only after the error analysis shows entity or ordinal confusion. Trial a reviewer-supplied entity hint and slot-aware reranking. Compare against the same evidence without context. Keep a change only if chapter 14's paired analysis supports it within cost and safety budgets.

Further optional experiments in order of demonstrated need are a cross-encoder for ordering errors, probability calibration when enough labels exist, then a second model on a validated difficult slice. These are outside the estimate. Stop when expected review savings no longer exceed engineering and inference cost. A negative result is publishable.

## P4 · Portfolio presentation

**Essential for the portfolio goal, 1–2 days for F23 after evidence exists.** Update the public architecture, publish a synthetic fixture and frozen report, record a short walkthrough and document a rejected alternative. **Beneficial** add a reproducible trace viewer and a blinded manual comparison. Remove or qualify every unsupported performance and isolation claim.

## Planning and stop conditions

The finding ranges sum to 53–95 focused days including the optional F24 experiment. This is a rough sum of work packages, not calendar time. Shared implementation may reduce it. Domain adjudication, credential-owner coordination and live data collection may extend it. For a side project, finish the safe review-only slice and evaluation evidence before spending time on P3. P4 can follow P2 when P3 has no justification.

| Decision | Owner role | Safe default if unresolved |
|---|---|---|
| Requirement applicability and cardinality | Schema steward | Show conflicts and block a complete export |
| Permission to transmit or publish data | Data owner | Synthetic fixtures and local-only suggestions |
| Error ceiling and financial cap | Product owner | Manual review and no paid calls without configured budget |
| Re-enable automation or promote model | Engineer plus reviewer | Keep prior verified release or review-only mode |

Each milestone uses the [finding-specific acceptance tests](03-code-review-findings.md). The proposed ADRs remain open until approved.
