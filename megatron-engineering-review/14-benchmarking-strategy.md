# 14 · Benchmark protocol

**Status — proposed, no model or load results collected.** [06](06-evaluation-framework.md) defines labels, splits and denominators. This chapter specifies how to compare designs without moving the goalposts.

## Pre-register three questions

1. Does adding dense retrieval improve presented Recall@5 on unseen templates over the strongest lexical baseline, especially on abbreviations?
2. Given exactly the same candidates, does generation reduce consequential errors or active review time enough to cover its cost?
3. At a fixed approval precision floor, what share of work can be automated safely, including during failure and on unseen tenants?

Freeze primary metrics, comparison margins, cost cap, slices and stopping rule before unsealing the test set. Develop on development data, select thresholds on calibration, and compare the chosen configuration once on test. Predeclare one primary challenger per question. Treat additional slice comparisons as exploratory.

## Experiment ladder

| Run | Change | Controlled comparison |
|---|---|---|
| B0 | Human-only review of synthetic or authorized files | Time, corrections and independent quality audit without machine suggestions |
| B1 | Normalized exact schema lookup and abstain otherwise | Free coverage and ambiguity baseline |
| B2 | B1 plus token-aware lexical ranking, retain slot numbers | Best cheap local benchmark. Test existing weighted scorer separately with its missing metadata documented |
| B3 | Schema embeddings alone with correctly bound input | Dense recall versus B2 on the same unresolved columns |
| B4 | Lexical plus dense and stable rank fusion | Added retrieval value and marginal CPU. Record channel overlap |
| B5 | B4 plus frozen tenant-approved memory | Compare cold and warm history without leakage |
| B6 | B5 plus constrained model on the predeclared ambiguous slice | Same offered list and source evidence. Record local wins, model wins, ties and both wrong |
| B7 | Optional context or cross-encoder, one factor per run | Try context only where prior errors justify it. Never change context and model together in a causal comparison |
| Legacy | Snapshot of current policy using safe offline fixtures and stubbed provider | Reproduce old policy effects without exposing data or unsafe endpoints |

Keep test membership fixed. Report both **all-source policy performance** and **common-subset component performance**. Using only each configuration's self-selected difficult cases biases comparisons. Run an oracle diagnostic where the correct ID is inserted into the shortlist on development data only. A large improvement identifies candidate availability as a bottleneck. Never report oracle performance as deployment quality.

## Execution controls

- Manifest each run with commit, lockfile, OS, Python, CPU/GPU, RAM, worker limits, schema digest, data and split fingerprints, label version, random seeds, memory cutoff, prompt, model/provider, embedding revision, k, rank parameters, thresholds, cache state, budgets and UTC timestamps. Record when a provider revision is unavailable.
- Keep prompt development and cache entries split-specific. Document exact candidate ordering. Use fixed provider responses for CI. For live variability, repeat a predeclared ambiguous subset three times with independent cache-disabled calls under an approved cap. Report disagreement. Repeated calls are not independent new labeled cases.
- For human review use balanced assignment by reviewer and template difficulty, randomize manual/assisted order and avoid showing the same file twice to one reviewer. Define active time excluding recorded breaks, count corrections and compare only at matched audited quality. Track onboarding or learning effects.
- Preserve a private per-case ledger with original ordinal, expected action and acceptable IDs, ranks before/after fusion, presented IDs, selected ID, reason, policy action, final correction, usage status and failure class. Publish only synthetic or approved redacted records.

## Statistics and gates

Report raw counts, pooled and macro-by-file estimates and 95% uncertainty intervals. For paired deltas, resample whole independent template families with replacement, preserving both systems' rows within each sampled family. Use a fixed seed, 10,000 replicates and percentile endpoints. For unseen-tenant claims, cluster by tenant when enough independent tenants exist. Publish independent group counts, undefined replicates and sensitivity to dominant groups. Small or highly correlated groups warrant an inconclusive result.

**Why 20 correct decisions are insufficient.** For n independent Bernoulli successes and zero failures, the exact one-sided 95% lower bound is `0.05^(1/n)`, obtained by solving `p^n = 0.05`. With 20 successes that is about 86.1%. Reaching 99% requires at least 299 independent successes. These are mathematical illustrations. Columns in a template are correlated. A naive bootstrap of an all-correct set also returns all ones and understates uncertainty.

For the automation gate, preselect one representative automatic decision per independent sampled unit per route for a conservative independent audit, using probability-proportional-to-volume sampling if estimating decision-level precision. Document sampling weights and whether independence is defensible. Use the exact binomial lower bound only for an appropriate independent design. Otherwise obtain a justified cluster-aware bound or leave the route in shadow. Do not promote on the exploratory 500-column target alone. Report coverage and errors on the full ledger too.

| Decision | Proposed rule |
|---|---|
| Release safety | Zero invalid accepted IDs, unauthorized examples, duplicate writes or falsely resolved obligations in deterministic and fault suites |
| Retrieval | Lower 95% paired bound for Recall@5 delta ≥ −1 percentage point versus locked strongest local baseline. Prefer the simpler option in a practical tie |
| Model inclusion | Positive lower bound for paired correctness uplift on the predeclared common ambiguous slice, or a predeclared review-time benefit at non-inferior quality. Meet credit cap and safety gates |
| Automatic approval | One-sided lower precision bound ≥99% per enabled route, zero high-impact errors observed, supported traffic slices and explicit owner approval |
| Advanced ranking | Positive paired lower bound on exact-slot correctness on the declared context slice without safety or cost regression |

## Performance lab

Start with synthetic files of 10, 50 and 200 columns, first 50 rows sampled, short and near-limit byte sizes. Mix 0%, 50% and 100% ambiguous headers. Compare empty, 1,000 and 10,000 scoped memory records, one and five concurrent clients, and cold start, warm no-cache and warm cache. These are proposed workloads. Use a small pairwise covering set first. Run real inference only on a bounded, approved subset.

For each selected warm condition, run five warm-ups then at least 30 measured files for exploration. For release tail claims collect at least 200 per condition for p95, more for p99 with interval estimates. Time cold startup separately. Use deterministic provider stubs with normal, slow, timeout, 429 and 5xx behavior. Simulate database outage, restart, stale revision, lost response and concurrent finalization. Report attempts started and completed, partial results, timeouts, throughput, p50/p95, peak RSS, CPU, token distributions, hit rates, queue delay and rebuild-to-visible delay. Do not discard timeouts from the service-level denominator.

Initial lab targets on declared hardware are health p95 below 250 ms with five clients and a stalled provider, no new attempt after 30 seconds or the configured cap, and zero stale-memory decisions after revocation. The interactive deadline bounds new work. Record actual response completion independently. A passing stub run does not establish live-provider latency.

## Results sheet to populate after approval

| Run and slice | Files / groups / columns | Recall@5 | Correct auto / auto | Coverage | Wrong entity / slot | Review minutes | p95 | Credits / correct file | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Strongest local | Pending | — | — | — | — | — | — | — | Unmeasured |
| Same list + model | Pending | — | — | — | — | — | — | — | Unmeasured |

Publish the manifest, paired differences with intervals, risk–coverage curve, error taxonomy, representative failure walkthrough and release decision together. A zero-call local configuration can win.
