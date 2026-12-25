# 06 · Evaluation-driven development

**First deliverable after containment** — a small offline suite that fails on the reproduced bugs. Expand to a held-out corpus before claiming accuracy. [Evaluation flow](diagrams/evaluation-pipeline.md) · [Experiment protocol](14-benchmarking-strategy.md)

## Why today's number cannot answer the question

`training.py:111–135` synthesizes string/0/0.5 profiles and stores results by source spelling. `find_mismatches` compares names regardless of decision status. Duplicate spellings can overwrite predictions. Null targets are filtered out, so no-match behavior is untested. Lines 231–287 score before writing this batch's mismatches, which is useful for import diagnostics. Earlier imports can already be in memory. The next replay is contaminated. Report this as **pre-import agreement on valid rows** alongside raw, skipped, duplicate and conflicting counts. It is neither held-out quality nor approval safety.

## Corpus and labels

Start with a proposed 60-case deterministic suite across at least 12 synthetic files, then collect at least 50 independently sourced or independently authored template families and 500 labeled columns for exploratory comparisons. These are collection goals, not existing assets or sufficient proof of high precision. Keep synthetic, authorized historical and prospective results separate. Check permission before using or publishing the catalogue or any examples.

Each case needs a file group, template family, synthetic tenant ID, time cohort, source ordinal, original spelling or approved redaction, observed profile and permitted context, schema version, allowed target IDs, required-slot semantics, action label, severity, evidence references and adjudication status. Include a **no suitable target** class and a separate **insufficient evidence** class. Record alternatives only when a steward establishes equivalence.

| Synthetic seed | Expected result for the proposed fixture | Failure isolated |
|---|---|---|
| `Location City` with location context | `location_city`, subject to file checks | Canonical normalization |
| `NPI` with no entity evidence | Insufficient evidence, review | Overconfident plausible match |
| `NPI` with independently confirmed individual-provider meaning | `practitioner_npi` | Context sensitivity |
| `Correspondence City` in location section | `location_correspondence_city` | False description and near neighbor |
| Two processing-action location NPIs, explicitly numbered 1 and 2 | Preserve both exact slots at schema lines 1444 and 1492 | Family right, ordinal wrong |
| An analyst's internal UI color flag explicitly outside this crosswalk | No suitable target | Forced matching |
| Duplicate `Plan ID` and a ZIP containing leading zeros | Distinct source IDs or a visible input error, preserve lexical shape | Ingestion failure before AI |
| Two tenants with different approved meanings of the same alias | Only current scoped rule is available | Cross-tenant contamination |
| Required field corrected away after initial match | Obligation reopens | Post-review consistency |
| Instruction-like header, invalid model ID, null score, timeout | No unsafe approval or persistent effect | Trust boundary and degradation |

Have two reviewers independently label ambiguous and high-impact cases without model suggestions, double-label a random sample of easy files, and adjudicate disagreements with recorded rationale. Report raw agreement and disagreement by entity/slot. Keep unresolved cases as abstention tests. One-person labels must be disclosed as provisional. Do not count undisputed suggestions as ground truth.

## Leakage controls

Group duplicate files, export variants, source aliases derived from the same template and synthetic mutations together. Use a versioned group manifest with development, calibration and locked test partitions, initially 60/20/20 by family if counts allow. Keep enough examples per reported slice or label the estimate inconclusive. Never shuffle individual columns across partitions.

Run three tracks. **Cold** has no tenant history. **Warm** admits earlier approved files only, freezes the snapshot before each evaluation file and excludes its siblings and labels. **Unseen tenant** holds out whole tenants. A separate chronological repeat-template track may admit earlier siblings if declared, measuring reuse rather than generalization. Ban training writes, cache contamination and test-driven prompt edits. Retire a test set to development if used to diagnose and tune.

## Metric contract

Use one prediction per original source ordinal. Exclude required placeholders from column denominators. Count errors and timeouts in end-to-end results. Report numerator, denominator, file macro average, pooled rate, uncertainty and missingness. A zero denominator is undefined.

| Question | Metric and population |
|---|---|
| Is the answer retrievable? | Recall@1/3/5/10 = fraction of answerable retrieval cases with any acceptable ID in top k. MRR averages reciprocal rank of first valid answer, zero if absent. Score each channel and the exact presented list |
| Is the selector useful? | Top-one accuracy on answerable sources, abstentions counted as misses. Conditional accuracy when gold is offered. Paired rescues minus regressions against local top one. Report bypassed routes separately |
| Is automatic work safe? | Auto precision = correct automatic selections / all automatic selections, including false matches on no-target cases. Coverage = automatic selections / all real sources. Selective risk = 1 − precision |
| Does it know when to stop? | No-target precision/recall, inappropriate selection on ambiguous inputs, justified abstentions / all abstentions and missed answerable cases |
| Is it grounded? | JSON validity, offered-ID validity, supported reason/evidence fraction, correct entity and exact ordinal. Count fabricated references and in-set semantic errors separately |
| Does the workflow help? | Files with all applicable obligations resolved correctly / files attempted, correction rate, active review time, edits per file, unresolved exports and wrong high-impact approvals |
| Is the score meaningful? | When estimating probability of top-one correctness, reliability plot, Brier mean squared error and ECE with fixed bins, bin counts and route slices. Never compute calibration only on approved predictions |

Fit a simple calibration model only with development-derived predictions and independent calibration data, using route, score margin, channel agreement and conflict indicators. Freeze thresholds before test. Prefer a rule-based review policy if data is sparse. See [probability calibration guidance](https://scikit-learn.org/stable/modules/calibration.html).

## Release gates and regressions

- **Every change** runs parser, transition, collision, privacy, tenant and no-write invariants, plus deterministic model stubs. Any unsafe accepted output blocks release. Include the five probes from chapter 02. A failing production case becomes a redacted regression fixture.
- **Retrieval changes** publish paired Recall@5 and slot/entity slices. A provisional non-inferiority budget is one percentage point versus the strongest frozen local baseline. If the lower 95% bound on the delta is below −1 point, retain the incumbent pending more evidence.
- **Automation** stays off per route until a proposed one-sided 95% lower bound on precision reaches 99%, with no observed high-impact false approvals, adequate representative support and reviewed coverage. Report every slice. Ambiguous and high-impact identity cases remain human-reviewed by default. Chapter 14 explains why an all-correct tiny sample is insufficient.
- **Model or prompt changes** need incremental value under a fixed cost ceiling and no deterministic gate failures. Run synthetic replay on pull requests. Run real inference only in a budgeted, authorized release evaluation. A saved response tests software behavior, not live-provider quality.

## Limited role for a judge

A deterministic comparison against canonical IDs is stronger than asking another model to guess correctness. For explanation usefulness, optionally use a blinded rubric scoring entity specificity, evidential support and clarity from 0–2 each. Shuffle pair order, swap positions, pin the judge and repeat a subset. Compare against human ratings and publish disagreement, position flips and cost. Shared model biases, preference for verbosity and instruction-like inputs limit interpretation. A judge cannot overrule catalogue checks, grant approval or label its own outputs as gold.
