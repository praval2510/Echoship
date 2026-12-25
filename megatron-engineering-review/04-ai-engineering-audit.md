# 04 · AI engineering audit

**Treat this as retrieval and selective classification over a fixed catalogue.** The output space is closed except for explicit uncertainty. A successful answer identifies an existing field for the correct entity and slot, or explains why a reviewer must decide. The most useful marginal experiment is to measure what the LLM adds over a strong local ranker.

## Active pipeline versus unused machinery

| Stage and source | Verified mechanism | Consequence |
|---|---|---|
| Profile, `profiler.py:35–55,84–114` | Numeric → date → boolean → string. Length, null and uniqueness statistics use sampled rows | Identifiers can look numeric. The LLM gets null and uniqueness, but no length or sample values |
| Exact exits, `decision.py:210–235` | Schema name first, same-tenant memory second, both at 0.95 | A steward's correction can be shadowed. A frequency tie is not surfaced |
| Historical lookup, `memory.py:380–459` | Group by source, target, tenant. Count documents, average confidence, prefer tenant on fuzzy hits | Frequency reflects insert count, not observed successful uses. An unreviewed import can dominate |
| Memory search, `vector_store.py:37–47,71–114` | One source-target-category-tenant document per active record. Flat L2, score `1/(1+d²)` for Euclidean distance d | Exact nearest neighbors across all loaded tenants. Tenant text provides no access control |
| Target search, `target_schema.py:71–78,115–164` | Field, category, description and required flag encoded. Cosine search uses source name and currently empty type | No target datatype exists. A keyword fix restores the source signal but provides no typed ground truth |
| Fusion, `decision.py:18–77,243–296` | Two top-ten lists, max per normalized name, exact/fuzzy edits and sort | Scores came from different spaces. A score of 0.90 with fuzzy confidence 1 becomes 0.78 under `0.7s + 0.15h`. That is a demotion |
| Routing, `decision.py:309–359` | After early exits call the selector when best ≤0.95 **or** gap <0.10. Otherwise take rank one | The high-score bypass is strict at the boundary. A close pair can still fall back to auto-approval |
| Prompt, `llm_service.py:228–242,375–449` | One configurable OpenRouter model, default `openai/gpt-4o-mini`, temperature 0.1 and 500 output tokens. All resolved merged candidates plus up to five examples | Inline, unversioned instructions. Up to 22 distinct candidate contributions before deduplication. Top five returned to UI may omit the model's selection |
| Output, `llm_service.py:484–517,538–573,642–691` and `decision.py:97–151` | Strip fences, parse, default or clamp scores, reward top-one agreement and margin, blend again | No calibrated probability, evidence verification or explicit model abstention |
| Alternative scorer, `heuristics.py:153–219` and `backend/config.py:50–65` | Weighted name, datatype, length and category functions exist but are not called by the decision path | Treat as a candidate baseline only. Configured TOP_K does not set the two hardcoded tens |

The memory distance interpretation follows [FAISS metric documentation](https://github.com/facebookresearch/faiss/wiki/MetricType-and-distances). Even if a particular encoder outputs normalized embeddings, these score transforms need not be interchangeable. Measure vector norms and rank distributions at the pinned revision.

## Recommended order of operations

1. **Build a trustworthy candidate set.** Resolve an ordinal source ID against a versioned catalogue and approved tenant/template rules. Use a dictionary for exact lookup. If a rule conflicts with the canonical spelling, display both and abstain. Retain originals for export.
2. **Compare local retrieval channels.** Tokenize underscores, camel case and common abbreviations without losing numbers. Benchmark normalized RapidFuzz, target embeddings and scoped memory separately. Keep metadata and slot identifiers in each retrieval unit. Splitting a short field description into text chunks would detach it from its ID.
3. **Fuse only if it helps.** Compare best single channel with reciprocal rank fusion, summing `1/(c + rank)` over channels where a target appears. Start with c=60 as an experiment, use stable ID tie breaks and collapse repeated memory votes within a channel. Do not interpret the sum as correctness. Log the provenance even if one channel wins.
4. **Check feasibility before generation.** Known rule conflicts, absent entity evidence and ambiguous slots can go directly to a reviewer. Suggest alternatives even when abstaining. Use local top-k for no-key or restricted environments. Allow the model only when evidence could resolve the choice.
5. **Budget and verify.** Freeze the presented IDs, evidence dictionary, model configuration and prompt version. Cap input by measured tokens and prioritize contrasting candidates over repeated examples. Keep the chosen candidate visible even beyond the first five. Follow [05](05-hallucination-mitigation.md) for the result contract.
6. **Decide independently.** A valid selection is a proposal. Separately log the policy decision and final human action. Test route-specific confidence on new files before permitting automation.

## Model choice and orchestration

Keep the configured model as a comparison point where data policy permits. Select provider/model combinations with compatible structured output and approved retention. Compare a cheaper candidate or a stronger one only against the same frozen shortlist and budget. Record requested and served identities where available. Do not silently reroute private input after failure. Returning a local shortlist is a predictable fallback.

No agent tools, external research, SQL calls or autonomous planning are needed. A bounded state machine already matches the task. Model access should be limited to an inert selection response. A cross-encoder can jointly score header and candidate without a generative API, at the cost of per-pair inference. The [Sentence Transformers reranking guide](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) describes that architecture. Its benefit on terse roster vocabulary remains an open experiment.

## What could falsify this design

If lexical retrieval matches hybrid Recall@5 within the predeclared margin and costs less, keep lexical as the default. If the model rarely rescues a miss when gold is present, remove it from the default path. If gold is frequently absent, fix retrieval before prompt tuning. If annotators cannot distinguish two slots with the given evidence, add a contextual question or abstain. More confident wording cannot resolve a missing fact.

Findings [F06–F07](03-code-review-findings.md#f06), [F10](03-code-review-findings.md#f10), [F14](03-code-review-findings.md#f14), [F17](03-code-review-findings.md#f17) and [F24](03-code-review-findings.md#f24) define closure.
