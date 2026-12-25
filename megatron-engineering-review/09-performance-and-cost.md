# 09 · Performance and cost model

No actual request latency, token consumption, price, traffic volume, hardware throughput or savings were measured. The following are source-derived counts, illustrative arithmetic and proposed tests.

## Cost of one file

Let C be source count, U unresolved after exact exits, M active memory rows, G grouped rows, T=1,995 fields, d embedding dimensions and A paid network attempts including retries. Let H be eligible validated application-cache hits. Keep provider-side cached tokens separate from H.

| Current work | Source | Consequence and first measurement |
|---|---|---|
| Read every upload byte before selecting 50 rows | `ingestion.py:33–46` | Memory scales with upload bytes. Record peak RSS and parser time versus file size |
| Schema linear scan, DataFrame mask and fuzzy row loop | `target_schema.py:317–320`, `memory.py:403–455` | Up to O(C·T) schema comparisons plus O(U·G) fuzzy work and memory masks for schema misses. Measure per-route CPU |
| Encode each difficult source separately for two paths | `vector_store.py:98–102`, `target_schema.py:148–164` | Up to 2U single-item query encodes when both paths are available. Flat search costs O(U·M·d). Schema normalization and dot product cost O(U·T·d), plus full sort |
| Model invocation and backoff in a column loop | `decision.py:380–393`, `llm_service.py:244–348` | File time accumulates queue, HTTP, retries and sleeps. A 30-second HTTP timeout is not a file deadline |
| Re-encode all active memory on changes | `backend/main.py:178–181,316–318,470–473`, `training.py:270–275` | Build work grows with M. Time separate writes, rebuild and visibility |
| Full task documents and target options | `backend/main.py:508–514`, `frontend/app.js:72–83,519–526` | Listing transfers nested data. Each correction builds 1,995 choices. Measure payload and render time before adding UI complexity |

A single float32 target matrix at d=384 would be 1,995 × 384 × 4 = 3,064,320 bytes, about 2.92 MiB, excluding model weights, temporary arrays and process copies. At this size an approximate index for the catalogue needs a measured justification. The existing search repeatedly renormalizes that matrix. Normalize once and batch queries first.

An illustrative 50-column file with 20 calls averaging two seconds each spends about 40 seconds in serial provider time before retries or local work. That is arithmetic, not an observed latency. The configured 30 RPM and 14,400 RPD are local limits. Duplicate workers, restarts and retry paths invalidate any assumption of a global cap.

## Metering

1. Capture attempt ID, returned usage, provider/model, price revision where applicable, cache mode and status. [OpenRouter usage accounting](https://openrouter.ai/docs/use-cases/usage-accounting) documents returned tokens and credits. Prefer reconciled provider charges, including any additional billed units. Record missing usage as unknown.
2. For estimates only, sum per attempt `(uncached_input × input_rate + cached_input × cached_rate + billed_output × output_rate) / rate_unit + other_fees`. Partition token categories to avoid double billing. Never add this estimate on top of reported charges.
3. File model cost is the sum of attributable attempts including failed billable attempts. A validated application-cache hit has zero new provider call cost. Track infrastructure and reviewer time separately. Include abandoned files in total spend.
4. Report cost per attempted file, per correctly completed file and per correct automatic decision. For the latter two, divide all relevant spend by adjudicated outcomes, state sample coverage and leave zero denominators undefined. Also report reviewer minutes saved relative to manual review.
5. Reserve an upper estimate before each attempt. Stop when remaining time or credits cannot cover it. Release on confirmed usage and reconcile unknowns later. Track per-file, tenant and deployment ceilings.

## Optimization order and decision rules

| Change | Expected benefit | Regression check |
|---|---|---|
| Indexed exact maps, shared encoder, pre-normalized matrix and batched embeddings | Less repeated CPU and model memory | Compare ordered IDs on fixed fixtures including ties and numeric tolerances |
| Deduplicate repeated **equivalent** profiles, keep source ordinals and differing entity/slot context separate | Fewer encodes and calls | Preserve output cardinality and never merge different contexts |
| Cap candidates and examples by input tokens | Less prompt cost and distraction | Plot presented Recall@k and selector accuracy versus tokens. Remove redundant examples first |
| Bounded concurrency and one end-to-end deadline | Better tail behavior and backpressure | Compare queue p95, provider 429s, cancellation and health under load |
| Scoped TTL cache only after validation | Avoid repeated spend where reuse exists | Compare cold/warm traces and invalidate on model, policy, data or permission change |
| Incremental memory publication, pagination and task projections | Lower refresh time and list payload as history grows | Verify revocation visibility, deterministic paging, revision mismatch and payload size |

Start with a **proposed** synthetic interactive budget of 30 seconds, at most ten outbound attempts including retries per file, at most two concurrent provider calls per worker and a separate configured credit limit. Short-circuit remaining disputed columns to human review when exhausted. These targets deliberately trade coverage for a bounded wait. Benchmark usability before adopting them. See [14](14-benchmarking-strategy.md) for the workload and [F15–F17](03-code-review-findings.md#f15) for closure criteria.
