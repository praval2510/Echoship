# Megatron engineering review

**20 December 2026 · Repository snapshot `ce6fecbfcd6ab98e932cfcddfe0164a812f63bf8` · Analysis and planning only**

> **Immediate security action.** A tracked MongoDB URI in `env.example` line 5 contains credentials. A populated URI also appears in earlier Git history. Treat exposed credentials as compromised. Revoke or rotate them, review access logs and replace the example with inert configuration before distribution. No credential was tested, copied into this review or changed. See [containment](08-security-and-reliability.md).

## Executive decision

Keep the application and redesign how it decides, learns and proves correctness. The strongest portfolio project here is a **provider-roster schema mapper that knows when to defer to a human**. Its core challenge is matching a messy file to 1,995 targets across six entity categories without silently approving the wrong entity or numbered slot. An autonomous agent, larger model or distributed stack is unnecessary to establish that capability.

**Current readiness — suitable for an isolated synthetic prototype after containment. Shared production use should wait.** Four critical findings concern the tracked credential, tenant boundaries, implicit approval and invented model choices. The current architecture can allow a wrong mapping to pass both model selection and human review without anyone affirmatively choosing it.

| Evidence from this review | Why it changes the plan |
|---|---|
| A simulated out-of-set answer at 0.99 became an auto-approved `location_npi` choice | Make selection fallible and validate the offered ID before applying policy |
| Direct finalization labeled a 0.2 reject and nine blank-source placeholders approved | Protect the final artifact on the server even when model validation works |
| Ten literal true markers are recognized. Five Y markers and one conditional marker are ignored | Resolve business semantics explicitly and recheck obligations after edits |
| The full catalogue has 1,432 names ending in numeric tokens and no datatype keys | Benchmark exact slot and entity correctness. More generic semantic retrieval alone may miss the problem |
| Historical examples can cross tenant boundaries. Import agreement writes into future memory | Scope evidence before retrieval and isolate evaluation from learning |

The first two rows are [isolated synthetic probes](02-current-architecture.md#verification-record) using actual function bodies and controlled dependencies. They establish possible behavior, not production rates. No live model, MongoDB, end-to-end service or performance benchmark was run. The scorecard is an engineering assessment. All target scores, thresholds, costs, effort and workloads are proposals or estimates.

## Reading guide

| If you want to… | Read |
|---|---|
| Understand the problem and the actual system | [01 · Product and schema](01-project-understanding.md) · [02 · Routes, architecture and checks](02-current-architecture.md) |
| Triage issues with source references | [03 · Findings and acceptance tests](03-code-review-findings.md) · [08 · Security and reliability](08-security-and-reliability.md) |
| Understand model behavior and how to verify answers | [04 · AI audit](04-ai-engineering-audit.md) · [05 · Hallucination mitigation](05-hallucination-mitigation.md) |
| Establish credible results | [06 · Evaluation framework](06-evaluation-framework.md) · [14 · Benchmark protocol](14-benchmarking-strategy.md) |
| Operate the service | [07 · Observability and LLMOps](07-observability-and-llmops.md) · [09 · Performance and cost](09-performance-and-cost.md) |
| Decide what to build | [10 · Proposed architecture](10-proposed-architecture.md) · [11 · Trade-offs](11-technology-tradeoffs.md) · [15 · Proposed ADRs](15-architecture-decision-records.md) |
| Plan the work and present it | [12 · P0–P4 roadmap](12-implementation-roadmap.md) · [13 · Hiring-manager scorecard and demo](13-recruiter-perspective.md) |

**Mermaid diagrams** · [Current architecture](diagrams/current-architecture.md) · [Current data flow](diagrams/data-flow.md) · [Current LLM execution](diagrams/llm-execution.md) · [Proposed architecture](diagrams/proposed-architecture.md) · [Proposed failure handling](diagrams/error-handling.md) · [Evaluation pipeline](diagrams/evaluation-pipeline.md)

## What to approve first

Contain the credential and transport issues. Then reproduce the decision and finalization failures as permanent regression tests. Make the application safe in review-only mode, close cross-tenant paths and stage all learning. Only then compare retrieval channels and measure whether the LLM improves outcomes over the same shortlist. The first portfolio milestone is a reproducible failure, fix and evaluation, with an independently inspectable trace.

## Finding index

Priority is sequencing. Severity is potential harm in a shared deployment. Days are rough focused engineer-days, including focused tests. [Chapter 12](12-implementation-roadmap.md) distinguishes essential, beneficial and conditional work.

| ID | Severity | Priority | Finding | Days |
|---|---|---|---|---:|
| [F01](03-code-review-findings.md#f01) | Critical | P0 | Exposed database credential | 0.5–1 |
| [F02](03-code-review-findings.md#f02) | High | P0 | Transport verification defaults off | 0.5–1 |
| [F03](03-code-review-findings.md#f03) | Critical | P0 | Tenant name is a preference without enforcement | 4–7 |
| [F04](03-code-review-findings.md#f04) | Critical | P0 | Review silently converts uncertainty into approval | 3–5 |
| [F05](03-code-review-findings.md#f05) | High | P0 | Required fields have ambiguous rules and fake sources | 2–4 |
| [F06](03-code-review-findings.md#f06) | Critical | P0 | Unknown model choice inherits approval | 1–2 |
| [F07](03-code-review-findings.md#f07) | High | P0 | Confidence has no empirical interpretation | 1–2 |
| [F08](03-code-review-findings.md#f08) | High | P0 | Untrusted text crosses HTML and CSV boundaries | 1–2 |
| [F09](03-code-review-findings.md#f09) | High | P0 | Sample limit does not bound input work | 2–3 |
| [F10](03-code-review-findings.md#f10) | High | P0 | Prompt material and feedback lack trust controls | 2–3 |
| [F11](03-code-review-findings.md#f11) | High | P0 | Corrections and audit can diverge | 3–5 |
| [F12](03-code-review-findings.md#f12) | High | P1 | Review and saved task have different lifetimes | 3–5 |
| [F13](03-code-review-findings.md#f13) | High | P1 | CSV identity and profile signals drift | 2–3 |
| [F14](03-code-review-findings.md#f14) | High | P1 | Retrieval drops type and mixes incomparable scores | 3–5 |
| [F15](03-code-review-findings.md#f15) | High | P1 | Blocking work runs inside async routes | 2–4 |
| [F16](03-code-review-findings.md#f16) | High | P0 | Retries and quotas do not bound a file | 1–3 |
| [F17](03-code-review-findings.md#f17) | Medium | P1 | Cache stores unvalidated responses indefinitely | 1–2 |
| [F18](03-code-review-findings.md#f18) | High | P2 | Import accuracy measures replay agreement | 5–9 |
| [F19](03-code-review-findings.md#f19) | High | P1 | Startup and index refresh have no consistency contract | 3–5 |
| [F20](03-code-review-findings.md#f20) | High | P2 | Build and release lack reproducibility controls | 3–5 |
| [F21](03-code-review-findings.md#f21) | High | P0 | Import can promote invalid or conflicting labels | 2–4 |
| [F22](03-code-review-findings.md#f22) | High | P2 | No decision trace or cost attribution | 3–5 |
| [F23](03-code-review-findings.md#f23) | Medium | P4 | Published claims exceed evidence | 1–2 |
| [F24](03-code-review-findings.md#f24) | Medium | P3 | Independent column choices miss entity and slot context | 4–8 |

## Evidence boundaries

The review covers the 24 tracked files at the stated commit, all 1,995 JSON records, relevant Git history and the repository architecture image. Technology guidance is linked near the recommendations. Source paths and line numbers refer to the original snapshot. Application code, configuration, database, credentials and deployment were left unchanged. The review folder contains documentation only. All eight decision records await approval.
