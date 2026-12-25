# 13 · Hiring-manager assessment

**Current verdict.** I would invite a walkthrough of the problem and the failure cases. I would not accept this repository alone as evidence that the candidate can operate a reliable multi-tenant AI product. The exposed credential, implicit approvals and inability to demonstrate generalization would dominate a senior interview. A better model or more elaborate UI would have little influence on that judgment.

## Scorecard

These are review judgments on a 1–10 scale, not benchmark scores. A 1 indicates missing evidence or a critical breach, 3 a working prototype with basic controls, 5 a repeatable tested implementation, 7 a measured system with enforceable safeguards, and 9 sustained operational evidence under representative load. Ten requires exceptional independent validation. Targets assume implementation and successful gates. A written design earns no current points.

| Engineering dimension | Current | Target | Evidence and what would earn the target |
|---|---:|---:|---|
| AI and LLM engineering | 4 | 8 | Useful exact exits and a bounded task. Invalid substitution, duplicated confidence and missing context undermine trust. Earn 8 with scoped retrieval, strict abstention and route ablations |
| AI evaluation | 1 | 8 | Import agreement exists but no independent test or no-match set. Earn 8 with grouped replay, held-out error bounds, drift checks and reproducible decisions |
| Observability and LLMOps | 2 | 8 | Local counts and prints exist. Earn 8 by tracing rank to outcome, reconciling usage, versioning releases and rehearsing alerts |
| Software architecture | 4 | 8 | Clear service seams and typed objects. Globals, split drafts and inline rebuilds limit evolution. Earn 8 with durable state, pure policies and tested concurrency |
| Security and reliability | 1 | 8 | Credential exposure, insecure transport defaults and absent tenant boundaries are release blockers. Earn 8 with verified remediation, isolation, negative tests and recovery evidence |
| Production readiness | 2 | 7 | Setup guide and dependency list exist. No tracked CI, clean-build proof or restore drill. Earn 7 with locked release, offline smoke suite, load tests and rollback |
| Recruiter and portfolio value | 5 | 9 | Genuine domain complexity and a full review workflow stand out. Earn 9 with a reproducible case study, defensible failures and independently checkable results |

The combined dimensions deserve finer distinctions. These subordinate judgments use the same rubric and are not added to the main scores.

| Capability | Current → target | Reason |
|---|---|---|
| Retrieval and grounding | 4 → 8 | Two evidence channels exist. Demonstrate exact-slot recall, provenance and candidate containment |
| Human review and memory | 3 → 8 | Save, resume and correction exist. Prove no silent approvals, conflicting writes or stale reuse |
| Performance and cost | 2 → 7 | Early exits and cache intent exist. Show bounded tails and actual spend per correct file |
| Privacy and tenant isolation | 1 → 8 | Current history can cross tenants. Show scoped retrieval, egress controls and redaction tests |
| Fault tolerance | 3 → 7 | Retries and local suggestions exist. Prove deadline, restart, stale-index and dependency behavior |
| Maintainability and reproducibility | 3 → 8 | Separate services exist. Remove policy duplication and show clean builds and contract tests |

## What I would probe in an interview

| Prompt | A defensible answer today | Evidence to build |
|---|---|---|
| Why does this need AI? | A closed catalogue admits strong exact and fuzzy baselines. Semantics may help unfamiliar aliases | A paired table showing which ambiguous cases the model rescues and breaks |
| Why a vector index? | It permits local semantic search over prior examples. The current flat index is exact | Compare memory-on/off and exact lexical or matrix search before adding infrastructure |
| What does 95% mean? | Today it is often a hardcoded policy score. It cannot be read as a success probability | Reliability plot, support, route-specific risk/coverage curve and a disabled route |
| How does the system learn? | It stores prior corrections and imported mismatches. Model weights are unchanged | Frozen pre/post chronological replay with a conflicting correction and revocation |
| What if the model fails? | A local fallback exists but can inherit approval. The isolated fixture demonstrates the problem | A failure trace ending in review, with retries and spend bounded |
| How do you know the data stays private? | The current code cannot guarantee that. Headers and examples can leave the system | A synthetic two-tenant trace with enforced outbound policy and no raw telemetry |

## A three-minute demonstration after remediation

- **0:00–0:35** Show the schema and two synthetic files where `NPI` means different things. Explain why a valid target can still be wrong.
- **0:35–1:10** Run local-only retrieval. Show the ranked evidence, one easy match, one ambiguous field and a missing obligation. Explain which cases skip inference.
- **1:10–1:45** Replay the invented-ID fixture and an outage. Show a blocked approval, bounded attempts and the decision trace. Resolve the ambiguous row explicitly.
- **1:45–2:20** Resume after a restart. Finalize once, retry and show exactly one learning event. Switch synthetic tenants and demonstrate isolation.
- **2:20–3:00** Compare the strongest local baseline with the model-assisted route at equal risk. Explain a lost case, cost per file and a feature you chose to remove.

## Resume claims

**Supportable now** — “Built a FastAPI schema-mapping prototype combining exact matching, semantic retrieval, optional LLM selection and human corrections across a 1,995-field provider catalogue.” This describes implementation scope. The count is not a throughput or accuracy claim.

**Only after measurement** — report the held-out family and column counts, correct automatic decisions over all automatic decisions with a confidence interval, coverage at that risk, Recall@5 delta versus the strongest baseline, median active review minutes, p95 latency and reconciled credits per correctly completed file. State the workload and whether data is synthetic. Link to the run manifest. Retain a negative model result if the local baseline wins.

Avoid “trained an LLM,” “agentic platform,” “production-ready,” “secure multi-tenancy,” or a percentage from the import screen without evidence. A well-explained reduction in unsafe decisions under a fixed review budget is more persuasive than a long feature list.
