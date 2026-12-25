# 07 · From a wrong export back to its cause

**Operator question** — Was this wrong because retrieval omitted the field, the selector ignored it, the policy approved it, or the reviewer changed it? Today's `/memory/stats/` (`backend/main.py:211–238`) cannot answer. Its coverage is distinct active target strings divided by schema size. Invalid strings can inflate it. It says nothing about correctness. Cache size and rolling attempt counts also lack hit rates, costs and request attribution.

## Trace and event contract

Use [OpenTelemetry Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) for HTTP, database and explicit application spans. Start with redacted events and a local collector or test exporter. Send OTLP to an existing backend if available. [Langfuse's OTLP integration](https://langfuse.com/docs/opentelemetry/get-started) is an optional way to inspect model generations and evaluation associations when that workflow justifies storage and access management. Verify field mapping with synthetic traces before adoption. Pin the telemetry schema in the release manifest.

| Boundary | Span or event | Minimum information |
|---|---|---|
| API and profile | `mapping.run` → `profile.parse` | Trace ID, opaque run ID, byte and column buckets, sample count, parse outcome, duration |
| Retrieval | `column.decide` → `memory.lookup`, `schema.retrieve`, `candidates.merge` | Source ordinal, snapshot, embedding revision, channel sizes, ranks, margin, collision count and top-k truncation |
| Routing | `policy.route` | Exact, scoped rule, lexical, hybrid, LLM, abstain or degraded, plus reason, policy and threshold version |
| Generation | `llm.select` → one `llm.attempt` per network attempt | Requested and served model, provider when known, prompt version, parameters, cache outcome, attempt number, queue time, time to response, usage, credits and error class |
| Validation | `selection.validate` | Parse result, offered ID check, evidence check, reason, policy outcome. No raw answer |
| Review and export | `review.action`, `review.finalize`, `export.created` | Durable decision ID, review version, previous and final opaque field IDs in protected audit storage, action type, obligation outcome and elapsed active time |
| Learning | `import.validate`, `rule.commit`, `snapshot.publish` | Operation ID, accepted/invalid/conflict counts, revision lag, build time and visibility confirmation |

One interactive request owns one trace. Link later requests, retries of an operation and delayed reviewer actions through run and decision IDs. Do not keep a span open for days. If imports eventually use a worker, propagate trace context with the job, link retries and record queue delay separately. There are no tool calls today. Any future tool requires its own allowlisted operation, authorization result, duration and bounded status, with arguments redacted.

Example of a **synthetic** event shape, deliberately missing model usage after a transport failure.

```json
{"event":"decision.completed","run_id":"demo-07","ordinal":3,"route":"llm","prompt_rev":"p2","policy_rev":"r1","snapshot":"s4","attempts":1,"outcome":"review","reason":"provider_timeout","usage_status":"unknown","cost_credits":null}
```

Never use run, tenant, candidate or prompt IDs as unbounded metric labels. Restrict labels to enumerated route, release channel, outcome, error class and known model family. Keep sensitive audit records in a scoped store distinct from sampled diagnostic traces. Disable automatic body, header and prompt capture. Sample successes and retain sanitized failures within a defined retention limit. Keep cost and safety counters unsampled. Test the exporter with canary strings and verify its failure never blocks mapping.

## Three dashboards and actions

| View | Instruments | Initial trigger and response |
|---|---|---|
| Reliability | p50/p95/p99 queue, profile, retrieval, inference and total time, throughput, cancellation, timeout, 429/5xx, worker saturation and snapshot lag | More than 5% provider failures over 10 minutes with at least 20 attempts triggers local-only mode and investigation. Any revoked revision served disables memory |
| Quality | Route mix, conflict and abstention rates, rank of later correction, wrong entity/slot categories, audit precision by release with support, unresolved obligations | Any accepted invalid ID, cross-tenant evidence or invalid export blocks the affected route. A rise of 10 percentage points in corrections over a matched 100-review window prompts investigation |
| Economics | Paid attempts and retries per file, input/output tokens, usage missingness, cache hits among eligible lookups, spend per completed file and per correct automatic result | Warn at 80% of a configured daily cap, stop new paid calls at the cap. Unknown usage keeps its reservation until reconciled |

These thresholds are proposals. Set real baselines before paging. Low-volume demos should surface counts and testable alerts rather than unstable rolling percentages.

## Feedback and release operations

Separate the original suggestion, displayed alternatives, reviewer action, final target and adjudicated outcome. Reviewers see a biased subset. Randomly audit accepted and unmodified rows with the suggestion hidden, stratify by route and weight to the deployment mix. Compare current traffic to the release corpus by field family, missingness, template novelty and route distribution. A shift is an investigation trigger, not proof of quality decay.

Track releases by code commit, schema fingerprint, model revision, prompt, retrieval settings, calibration artifact, memory cutoff and policy. Shadow changes first on consented or synthetic traffic without writes. Roll back model, prompt and policy as a compatible bundle if invalid acceptances occur. Never roll a memory snapshot back across a revocation. Verify [F22](03-code-review-findings.md#f22) by reconstructing one complete correction and one outage from the event stream alone.
