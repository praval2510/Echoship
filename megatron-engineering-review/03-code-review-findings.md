# 03 · Findings register

Severity describes potential consequence under shared deployment. Priority orders work. **V** means behavior verified by inspection or an isolated probe. **R** means a risk supported by design evidence. Neither implies an observed incident. Expected impacts are predictions. Estimates are focused engineer-days including local tests, excluding access approval, label collection and external incident response. Chapters 04–15 expand these findings. See [11](11-technology-tradeoffs.md) for comparative costs and [12](12-implementation-roadmap.md) for dependencies.

References use repository paths. Bare Python service names live in `backend/services/`. [Probe definitions and limitations](02-current-architecture.md#verification-record) apply throughout.

## F01

**Exposed database credential** — Critical · P0 · V · 0.5–1 engineer-days

[env.example:5](../env.example#L5) · [.gitignore:1–4](../.gitignore#L1) · [README.md:87–95](../README.md#L87) · Git 836295b and e4e51c5

**Inspection points.** Example environment, ignore rules and setup instructions. Runtime consumer `backend.config.MONGO_URI`.

- **Current behavior.** The tracked example contains a credential-bearing MongoDB URI. Earlier history includes a populated .env URI. The .env ignore entry is a comment.
- **Root cause and exposure.** Copyable configuration mixes secrets with defaults. Anyone with a copy may have the credential. Validity and access are unknown.
- **Recommendation.** Revoke or rotate first, inspect access history, use an unprivileged replacement through runtime configuration, publish inert placeholders and enable secret checks.
- **Alternative.** A local ignored file works for development. A managed store adds administration but suits shared deployment. History cleanup alone leaves exposed copies usable.
- **Expected impact.** Retire the exposed access path and prevent accidental recommit.
- **Acceptance.** Owner confirms revocation and log review. A clean checkout contains no live credentials, .env is ignored, and a synthetic secret fixture fails CI.

## F02

**Transport verification defaults off** — High · P0 · V · 0.5–1 engineer-days

[backend/config.py:82–84](../backend/config.py#L82) · [backend/__init__.py:5–19](../backend/__init__.py#L5) · [llm_service.py:261–267](../backend/services/llm_service.py#L261) · [env.example:18–19](../env.example#L18)

**Inspection points.** Package initialization, `_hf_backend_factory` and `call_llm_api`.

- **Current behavior.** The default disables certificate checks for model downloads and OpenRouter. Import suppresses warnings.
- **Root cause and exposure.** A development workaround is process-wide. An untrusted connection could expose prompts or corrupt artifacts.
- **Recommendation.** Require verification and a trusted CA bundle, fail closed on certificate errors and pin model revision.
- **Alternative.** An offline model bundle removes the download path but needs controlled updates. It cannot protect API calls.
- **Expected impact.** Restore server authentication for both paths.
- **Acceptance.** Both clients reject an untrusted test certificate and accept the configured CA. No warning suppression or insecure production flag.

## F03

**Tenant name is a preference without enforcement** — Critical · P0 · V · 4–7 engineer-days

[backend/main.py:48–54,194–245,417–475,492–581](../backend/main.py#L48) · [backend/models.py:81–90](../backend/models.py#L81) · [memory.py:84–115,397–459](../backend/services/memory.py#L84) · [vector_store.py:37–45,86–114](../backend/services/vector_store.py#L37) · [llm_service.py:405–415](../backend/services/llm_service.py#L405)

**Inspection points.** `list_tasks`, `get_task`, `commit_memory_changes`, `normalize_data`, `exact_match`, `fuzzy_match`, `query_memory_vector` and `build_llm_prompt`.

- **Current behavior.** Unauthenticated routes read and mutate data. Exact and fuzzy paths can reuse another tenant. Global vector hits can become prompt examples. Probe B accepts omitted tenant.
- **Root cause and exposure.** Caller-supplied labels and similarity boosts substitute for authorization. Cross-customer influence and disclosure are possible.
- **Recommendation.** Derive tenant membership from verified identity, enforce object permissions, isolate retrieval before search, separate admin operations and restrict origins. Disable global normalization on the public API.
- **Alternative.** A local, loopback-only single-workspace demo with synthetic data is cheaper during repairs. Separate databases are stronger but operationally heavier.
- **Expected impact.** Bound every read, write, example and administrative action to its authorized scope.
- **Acceptance.** All 22 routes have documented policies. Two-tenant tests show zero foreign rows, prompt examples, cache hits or writes, including guessed object IDs and history/stats.

## F04

**Review silently converts uncertainty into approval** — Critical · P0 · V · 3–5 engineer-days

[frontend/app.js:153–177,192–225,227–269](../frontend/app.js#L153) · [backend/main.py:252–348](../backend/main.py#L252) · [backend/models.py:122–156](../backend/models.py#L122)

**Inspection points.** `renderReview`, `finalizeReview`, `start_review_session`, `submit_review` and `finalize_review`.

- **Current behavior.** An untouched row defaults to approve. Submit saves only rejections with corrections. Finalize accepts no submission and labels every other row approved. Probe E reproduced it.
- **Root cause and exposure.** There is no authoritative row state or transition guard. The browser also supplies original decisions. Weak or absent suggestions can leave as trusted mappings.
- **Recommendation.** Persist server-generated decisions and require explicit approve, correct or leave-unmapped actions for uncertain rows. Verify IDs, membership, version and final state server-side.
- **Alternative.** Requiring a click on every row is simpler but slower. Permit explicit batch approval only for a separately validated low-risk set.
- **Expected impact.** Ensure exported approvals correspond to real decisions.
- **Acceptance.** Direct finalize, untouched rejects, unsaved edits, forged rows and stale versions yield no approved export or memory write. A valid mixed batch round-trips all states.

## F05

**Required fields have ambiguous rules and fake sources** — High · P0 · V · 2–4 engineer-days

[target_schema.json:6310–6312,9460–9474,11620–11628](../target_schema.json#L6310) · [backend/models.py:16–46](../backend/models.py#L16) · [target_schema.py:178–237](../backend/services/target_schema.py#L178) · [backend/main.py:320–337](../backend/main.py#L320)

**Inspection points.** `_coerce_optional_str`, `get_required_fields`, `enforce_required_fields` and `finalize_review`.

- **Current behavior.** Only ten true strings count. Five Y and one conditional marker are skipped. Even a rejected selection satisfies presence. Missing entries are pseudo-columns that can be approved blank.
- **Root cause and exposure.** String coercion, presence testing before review and no separate obligation model conflate requirement with evidence. A future boolean true would also become empty.
- **Recommendation.** Version a steward-approved rule table. Represent pending obligations separately and recheck after corrections. Provide assignment, authorized default or documented exception.
- **Alternative.** Mark all nonstandard markers for manual resolution immediately. Blindly treating every Y as global could overconstrain unrelated files.
- **Expected impact.** Prevent false declarations of completeness and phantom memory.
- **Acceptance.** All 1,995 entries parse explicitly. Exercise each marker and applicable/inapplicable/unknown contexts. Removing the last valid source reopens the obligation. No synthetic source is learned.

## F06

**Unknown model choice inherits approval** — Critical · P0 · V · 1–2 engineer-days

[llm_service.py:454–517,642–691](../backend/services/llm_service.py#L454) · [decision.py:316–349](../backend/services/decision.py#L316)

**Inspection points.** `parse_llm_response`, `llm_select` and `decide_with_pipeline`.

- **Current behavior.** An unrecognized choice defaults to rank one with the model's rationale and score. Null confidence can escape parsing. Probe C produced 0.99 approval and D raised TypeError.
- **Root cause and exposure.** Syntactic JSON acceptance is disconnected from the candidate set and downstream action.
- **Recommendation.** Validate a discriminated select/abstain contract against the exact presented IDs, schema and evidence. On any invalid result return review with no authoritative choice.
- **Alternative.** Provider-enforced schema reduces syntax failures but cannot establish truth. Local validation alone is portable and mandatory.
- **Expected impact.** Remove silent substitution and contain bad responses per column.
- **Acceptance.** Unknown, hidden, stale, null, nonfinite, truncated and malformed fixtures produce zero auto-approvals and no unhandled errors. Valid abstention survives export.

## F07

**Confidence has no empirical interpretation** — High · P0 · V · 1–2 engineer-days

[backend/config.py:58–60](../backend/config.py#L58) · [decision.py:97–151,210–235,339–358](../backend/services/decision.py#L97) · [llm_service.py:538–573](../backend/services/llm_service.py#L538) · [frontend/app.js:50–54,158–170](../frontend/app.js#L50)

**Inspection points.** `calculate_llm_confidence`, `combine_confidence`, `create_decision` and `confClass`.

- **Current behavior.** Exact hits receive 0.95. Model confidence gets agreement and margin adjustments, then more heuristic credit. Disagreement can assign another target's score. Probe D turned 0.82 into 0.97.
- **Root cause and exposure.** Correlated signals are counted repeatedly. A ranking score is displayed as a probability and controls approval.
- **Recommendation.** Disable score-based auto-approval initially. Separate rank, model answer, policy state and reviewer action. Enable narrow routes only under the held-out gate in 06.
- **Alternative.** A higher threshold is cheap but cannot repair unrelated or correlated scores. Fit a calibrator only with sufficient independent data.
- **Expected impact.** Make review load and error risk measurable.
- **Acceptance.** No unsupported route auto-approves. Disagreement always goes to review. The UI labels uncalibrated scores, and promotion requires documented route-level precision and support.

## F08

**Untrusted text crosses HTML and CSV boundaries** — High · P0 · V · 1–2 engineer-days

[frontend/app.js:164–171,284–293,340–383,542–554,716–735](../frontend/app.js#L164)

**Inspection points.** `renderReview`, `renderMemoryTable`, `renderTasksTable`, training submit handler and `downloadCSV`.

- **Current behavior.** Headers, saved names, memory and errors enter innerHTML. CSV uses comma joins and converts numeric zero to empty.
- **Root cause and exposure.** Data and markup share a string. Delimiters can corrupt rows. Script execution or spreadsheet formula interpretation depends on the consuming environment.
- **Recommendation.** Build text nodes and event listeners. Use a CSV writer preserving zeros, plus an explicit spreadsheet-safe export policy. Keep raw interchange separately labeled.
- **Alternative.** A vetted auto-escaping view layer works but rewriting the UI is expensive. CSV quoting alone does not suppress formulas.
- **Expected impact.** Preserve record boundaries and reduce executable content exposure.
- **Acceptance.** Inert markup renders literally on every screen. Commas, quotes, CR/LF, Unicode and zero round-trip. Supported spreadsheet tests open dangerous-prefix cells as text or block them.

## F09

**Sample limit does not bound input work** — High · P0 · V · 2–3 engineer-days

[ingestion.py:33–50](../backend/services/ingestion.py#L33) · [backend/main.py:133–155,355–386](../backend/main.py#L133) · [backend/models.py:25–32,81–84,231–250](../backend/models.py#L25) · [training.py:29–59](../backend/services/training.py#L29)

**Inspection points.** `read_csv_preview`, `profile_schema`, `generate_mappings`, `ingest_training` and `load_training_excel_or_csv`.

- **Current behavior.** The entire CSV is decoded before sampling. Training reads the full upload and workbook. JSON lists and text have no application-level budgets.
- **Root cause and exposure.** Extension checks and sample count are mistaken for resource bounds. Large inputs may exhaust memory or trigger many requests.
- **Recommendation.** Enforce byte limits before buffering, stream preview, cap expanded workbook size, rows, columns, field length, profiles and changes. Validate shape before inference.
- **Alternative.** A proxy cap helps ingress but misses expanded content. Queue large imports later if demand warrants.
- **Expected impact.** Bound CPU, memory, disk and inference exposure.
- **Acceptance.** Each configured limit passes at the boundary and fails one over with a typed 413/422 before inference or writes. Temporary files are removed after success, error and cancellation.

## F10

**Prompt material and feedback lack trust controls** — High · P0 · V · 2–3 engineer-days

[llm_service.py:228–242,356–451](../backend/services/llm_service.py#L228) · [training.py:251–266](../backend/services/training.py#L251) · [backend/main.py:57–64,378–381](../backend/main.py#L57) · [llm_service.py:510–516](../backend/services/llm_service.py#L510)

**Inspection points.** `build_llm_prompt`, `parse_llm_response`, `ingest_training_data` and `validation_exception_handler`.

- **Current behavior.** Headers and historical text enter instructions directly. The model is asked about samples it never receives. Raw response text, validation details and training labels can reach logs or clients.
- **Root cause and exposure.** There is no outbound policy, evidence vocabulary or redaction boundary. Sensitive names or misleading instructions could affect answers.
- **Recommendation.** Default to local-only for unapproved data. Permit bounded metadata and reviewed examples, separate instructions from data, validate evidence and redact logs/errors.
- **Alternative.** Omit examples entirely for a cheaper baseline. A local model reduces external exposure but still needs validation and operating capacity.
- **Expected impact.** Limit disclosure and make explanations checkable.
- **Acceptance.** Network capture on synthetic fixtures shows only allowlisted fields. No raw canaries reach logs. Instruction-like data cannot create an invalid approval or trigger a write.

## F11

**Corrections and audit can diverge** — High · P0 · V · 3–5 engineer-days

[memory.py:126–154,208–319,356–426](../backend/services/memory.py#L126) · [backend/main.py:304–318,459–481](../backend/main.py#L304) · [backend/models.py:231–239](../backend/models.py#L231)

**Inspection points.** `add_memory_record`, `bulk_commit`, `build_heuristic_table`, `exact_match` and `commit_memory_changes`.

- **Current behavior.** Corrections append active rows. Bulk changes run unordered then audit separately. Creates skip that audit. Counts reflect requested operations. Missing old IDs can still lead to replacements.
- **Root cause and exposure.** No shared write invariant, concurrency check or idempotency key. Partial updates can disable a good mapping or create competing truths.
- **Recommendation.** Use typed commands, validate targets and expected versions, commit scoped active rule and audit together, count confirmed operations and deduplicate retries.
- **Alternative.** A single versioned rule document with embedded bounded history is simpler on standalone MongoDB. Multi-document transactions need a compatible topology.
- **Expected impact.** Make edits recoverable and prevent stale votes from winning.
- **Acceptance.** Failure injection leaves old or new committed state with matching audit. Concurrent edits have one winner. Replay adds no duplicate. Unknown targets and inactive IDs fail.

## F12

**Review and saved task have different lifetimes** — High · P1 · V · 3–5 engineer-days

[backend/main.py:67–72,252–261,339,492–581](../backend/main.py#L67) · [frontend/app.js:273–282,568–683](../frontend/app.js#L273)

**Inspection points.** `start_review_session`, `finalize_review`, `save_task`, `update_task_data`, `resumeTask` and `completeTask`.

- **Current behavior.** Sessions are unbounded process dictionaries. Cancel clears the UI. Save creates snapshots. Resume reconstructs without candidates and restores corrections on a timer. Task status can change independently.
- **Root cause and exposure.** Parallel state models and a destructive finalize lose context on restart, retry or worker change.
- **Recommendation.** Make a versioned review the authority, save/resume by ID, persist outcome and idempotency response, expire abandoned drafts and reconcile legacy snapshots.
- **Alternative.** Sticky sessions reduce worker misses but do not survive restart. A separate session cache adds another consistency problem.
- **Expected impact.** Keep interrupted decisions and prevent duplicate learning.
- **Acceptance.** Restart between submit and finalize, retry a lost response and race two tabs. Recover identical candidates/actions, one terminal artifact and one memory effect. Stale saves receive 409.

## F13

**CSV identity and profile signals drift** — High · P1 · V · 2–3 engineer-days

[ingestion.py:36–46](../backend/services/ingestion.py#L36) · [profiler.py:35–55,75–114](../backend/services/profiler.py#L35) · [backend/config.py:70–77](../backend/config.py#L70)

**Inspection points.** `read_csv_preview`, `infer_dtype` and `profile_columns`.

- **Current behavior.** Probe A lost a duplicate header, showed different preview and row keys, counted an empty city as present and classified 0/1 as number. Header-only files yield no profiles.
- **Root cause and exposure.** A dictionary collapses duplicate names. Sampling uses a prefix and implicit null/type conventions.
- **Recommendation.** Use positional source IDs and a reversible name map, explicit blank policy, identifier/flag hints and sample counts. Reject ambiguous legacy inputs until supported.
- **Alternative.** Reject duplicates permanently for simplicity or preserve them by ordinal. A larger sample costs I/O and still cannot recover lost keys.
- **Expected impact.** Avoid irreversible column loss and misleading type evidence.
- **Acceptance.** Duplicate and normalized-collision fixtures preserve all positions or explicitly fail. Blank/BOM, leading-zero ID, binary flag, sparse and header-only cases match a written contract.

## F14

**Retrieval drops type and mixes incomparable scores** — High · P1 · V · 3–5 engineer-days

[decision.py:18–77,235–296](../backend/services/decision.py#L18) · [target_schema.py:71–76,115–164](../backend/services/target_schema.py#L71) · [vector_store.py:71–114](../backend/services/vector_store.py#L71) · [heuristics.py:153–219](../backend/services/heuristics.py#L153)

**Inspection points.** `decide_with_pipeline`, `query_target_similarity`, `query_memory_vector`, `merge_candidates` and `rank_candidates`.

- **Current behavior.** The second argument binds to source_samples, leaving target-query dtype empty. Memory uses transformed squared L2, schema cosine. Max merge loses provenance. A fuzzy nudge can lower a score. The weighted ranker is unused.
- **Root cause and exposure.** Signature drift and untested fusion mix ranks, distances and confidence. No target specifies datatype.
- **Recommendation.** Make parameters keyword-only, unify query contracts, record separate ranks, add a lexical baseline and compare rank fusion with simpler retrieval. Preserve slot tokens.
- **Alternative.** Normalizing both vector paths simplifies score comparison but distributions still differ. Learned ranking needs labels.
- **Expected impact.** Make retrieval errors attributable and recover missing candidates if experiments support it.
- **Acceptance.** Spy sees intended dtype. Every candidate exposes channel ranks. Unknown targets are excluded. Publish Recall@k before and after on identical splits, including numbered slots.

## F15

**Blocking work runs inside async routes** — High · P1 · V · 2–4 engineer-days

[backend/main.py:141–155,355–377](../backend/main.py#L141) · [decision.py:380–393](../backend/services/decision.py#L380) · [llm_service.py:91–110,250–348](../backend/services/llm_service.py#L91) · [training.py:111–132](../backend/services/training.py#L111)

**Inspection points.** `generate_mappings`, `decide_bulk`, `call_llm_api` and `generate_agent_mappings`.

- **Current behavior.** Sequential mapping invokes synchronous pandas, embedding, MongoDB, HTTP and sleeps from async handlers.
- **Root cause and exposure.** Async syntax does not offload direct calls. A slow column can delay unrelated work on that worker.
- **Recommendation.** Isolate synchronous work behind bounded executors, batch local encodes, use cancellable outbound I/O and preserve source order. Defer large jobs when the interactive budget is exceeded.
- **Alternative.** Synchronous route handlers offer a small first patch with finite thread capacity. A durable queue adds recovery and more operational cost.
- **Expected impact.** Keep short requests responsive during slow inference.
- **Acceptance.** In the 14 load fixture, health p95 stays below 250 ms during a stalled provider. In-flight work respects the configured bound. Cancellation stops new calls.

## F16

**Retries and quotas do not bound a file** — High · P0 · V · 1–3 engineer-days

[llm_service.py:65–119,244–348](../backend/services/llm_service.py#L65) · [backend/config.py:90–95](../backend/config.py#L90)

**Inspection points.** `RateLimiter.wait_if_needed`, `record_request` and `call_llm_api`.

- **Current behavior.** Quota check and record are separate. The limiter sleeps holding its lock. A 429 has its own clock outside ordinary attempts. Per-process limits reset on restart.
- **Root cause and exposure.** No single deadline, reservation or file spend ceiling. Repeated waits and attempts multiply across columns.
- **Recommendation.** Reserve atomically per attempt, use monotonic deadlines, jittered transient retries within one cap, and short-circuit repeated failures to review. Apply ingress quotas too.
- **Alternative.** One process with conservative quotas is sufficient initially. A shared budget ledger is needed for independent replicas.
- **Expected impact.** Bound provider failure impact and avoid silent spend escalation.
- **Acceptance.** Fake-clock tests cover 429, timeout, 401, retry-after, parallel calls and exhaustion. No starts after deadline or over budget. Permanent errors are not retried.

## F17

**Cache stores unvalidated responses indefinitely** — Medium · P1 · V · 1–2 engineer-days

[llm_service.py:142–186,213–242,270–278,661–685](../backend/services/llm_service.py#L142)

**Inspection points.** `LLMResponseCache.get`, `set`, `call_llm_api` and `llm_select`.

- **Current behavior.** A prompt-only digest is checked before selecting the model. Raw successful HTTP JSON is cached before content validation. No expiry or capacity limit exists.
- **Root cause and exposure.** Response caching conflates HTTP success with a reusable decision. A malformed result can repeatedly force fallback.
- **Recommendation.** Disable first, then cache only validated choices by authorized scope and versioned semantic input with TTL and size bounds.
- **Alternative.** No cache is simpler and more private if hit rates are low. A distributed cache adds invalidation and access controls.
- **Expected impact.** Prevent stale reuse and memory growth.
- **Acceptance.** Model, prompt, schema, policy, tenant and memory revision changes miss. Invalid content never hits. Expiry and eviction hold under concurrent load.

## F18

**Import accuracy measures replay agreement** — High · P2 · V · 5–9 engineer-days

[training.py:96–138,156–186,231–287](../backend/services/training.py#L96) · [frontend/app.js:723–731](../frontend/app.js#L723) · repository inventory in 02

**Inspection points.** `generate_agent_mappings`, `find_mismatches`, `ingest_training_data` and training results rendering.

- **Current behavior.** Import constructs synthetic string profiles, indexes predictions by header, compares selected names even on rejects and then writes errors to the same memory used on later runs.
- **Root cause and exposure.** No frozen test split, no abstention labels, and no distinction between selection and safe approval. Re-import can reward memorization.
- **Recommendation.** Create read-only grouped evaluation with frozen artifacts, independent labels, route-level metrics and paired comparisons. Rename the existing number import agreement.
- **Alternative.** A small deterministic smoke set is cheap and essential early. An LLM judge cannot replace domain labels.
- **Expected impact.** Make quality claims reproducible and regressions visible.
- **Acceptance.** Evaluation makes zero writes, split overlap checks pass, fixtures distinguish reject from correct approval, and each release has counts, uncertainty and baseline deltas.

## F19

**Startup and index refresh have no consistency contract** — High · P1 · V · 3–5 engineer-days

[backend/main.py:91–126,178–181,316–318,408–410,470–473](../backend/main.py#L91) · [vector_store.py:29–83](../backend/services/vector_store.py#L29) · [target_schema.py:96–112,155–164](../backend/services/target_schema.py#L96)

**Inspection points.** `startup_event`, `root`, `initialize_embeddings`, `build_faiss_index`, `build_target_embeddings` and `query_target_similarity`.

- **Current behavior.** Startup requires MongoDB and target embeddings. Two services can load the encoder separately. Mutations rebuild all memory inline in one process. Root always answers OK after boot.
- **Root cause and exposure.** Multiple mutable caches lack a shared revision. Other workers may retain disabled records. Rebuild failures can follow durable writes.
- **Recommendation.** Share one encoder, publish an immutable scoped snapshot with revision, check freshness before use and bypass stale memory. Separate readiness from liveness.
- **Alternative.** Stay single-worker with explicit reload first. Distributed invalidation is justified only after scaling.
- **Expected impact.** Make recovery deterministic and avoid using revoked mappings.
- **Acceptance.** With a failed rebuild, revoked memory never appears. After restart, revision and vector count reconcile. Missing required dependencies fail readiness or expose an explicit limited mode.

## F20

**Build and release lack reproducibility controls** — High · P2 · V · 3–5 engineer-days

[requirements.txt:1–13](../requirements.txt#L1) · [backend/models.py:11–12](../backend/models.py#L11) · [backend/__init__.py:10–19](../backend/__init__.py#L10) · [README.md:42–95,154–164](../README.md#L42) · [frontend/app.js:5](../frontend/app.js#L5)

**Inspection points.** Module dependencies, `field_validator` import, `_hf_backend_factory`, frontend `API` and launch instructions.

- **Current behavior.** Mixed version bounds, implicit Pydantic v2 API, unused Groq dependency, unpinned model and a hardcoded localhost API accompany manual setup. There is no tracked CI, deployment manifest or test suite.
- **Root cause and exposure.** No tested environment contract. Compatibility and clean startup are unknown, including optional SSL backend imports.
- **Recommendation.** Pin a tested Python and dependency closure, verify model artifacts, configure the API origin, add offline CI, a minimal image and rollback rehearsal.
- **Alternative.** A locked virtual environment is lighter for local use. A container makes reviewer setup and integration tests more repeatable.
- **Expected impact.** Allow a reviewer to reproduce a release without real credentials.
- **Acceptance.** Two clean builds resolve identical manifests. Offline tests and a synthetic browser journey pass. Readiness, rollback and restore are demonstrated.

## F21

**Import can promote invalid or conflicting labels** — High · P0 · V · 2–4 engineer-days

[backend/main.py:355–385](../backend/main.py#L355) · [training.py:29–61,81–93,156–176,251–275](../backend/services/training.py#L29) · [frontend/index.html:227–228](../frontend/index.html#L227) · [requirements.txt:1–13](../requirements.txt#L1)

**Inspection points.** `ingest_training`, `load_training_excel_or_csv`, `filter_valid_mappings` and `ingest_training_data`.

- **Current behavior.** Nonempty pairs become eligible. Mismatches insert individually at 1.0 without target membership checks. The UI advertises .xls while the dependency list omits the default legacy reader.
- **Root cause and exposure.** File shape stands in for label authority. The replay path writes directly, and extension handling is inconsistent.
- **Recommendation.** Stage a tenant-scoped diff, quarantine invalid/ambiguous pairs, support verified CSV/XLSX and a tested legacy reader, require approval and idempotent commit through F11.
- **Alternative.** A CSV-only interim migration is simpler but loses workbook compatibility. Preserve it via explicit conversion if legacy parsing is unavailable.
- **Expected impact.** Protect retrieval from poisoned or stale examples.
- **Acceptance.** Unknown, conflicting and duplicate rows get distinct counts. Dry run writes nothing. Replaying an approved import changes nothing. CSV, XLSX and XLS fixtures yield equivalent validated pairs.

## F22

**No decision trace or cost attribution** — High · P2 · V · 3–5 engineer-days

[backend/main.py:211–238](../backend/main.py#L211) · [llm_service.py:121–132,270–278,576–599](../backend/services/llm_service.py#L121) · [decision.py:168–188](../backend/services/decision.py#L168) · [training.py:244–249](../backend/services/training.py#L244)

**Inspection points.** `get_memory_stats`, `get_rate_limiter_stats`, `get_cache_stats`, `call_llm_api` and `create_decision`.

- **Current behavior.** Stats show active-memory coverage, local quota and cache size. Console lines and a merged score cannot connect model attempts, candidate ranks, cost, review and later correction.
- **Root cause and exposure.** No stable run ID, version manifest, normalized error taxonomy or usage accounting.
- **Recommendation.** Add redacted structured events and OpenTelemetry spans, usage reconciliation, per-route dashboards and a delayed feedback join.
- **Alternative.** Structured JSON plus offline aggregation is sufficient first. An OTLP backend helps investigate multi-stage failures once volume warrants it.
- **Expected impact.** Explain why a mapping changed and what it cost.
- **Acceptance.** Every synthetic decision joins to a route and revision. All attempts have usage or an explicit unknown reason. Trace canaries are absent and an outage alert is rehearsed.

## F23

**Published claims exceed evidence** — Medium · P4 · V · 1–2 engineer-days

[README.md:1–20,139,154–164](../README.md#L1) · [SYSTEM_ARCHITECTURE.md:164,173,251,260,325–329](../SYSTEM_ARCHITECTURE.md#L164) · [memory.py:397–426](../backend/services/memory.py#L397) · [vector_store.py:76–108](../backend/services/vector_store.py#L76)

**Inspection points.** Architecture narrative compared with `exact_match`, `build_faiss_index` and `query_memory_vector`.

- **Current behavior.** The documentation describes isolation, constant-time lookup, approximate search and database fallback that the code does not provide.
- **Root cause and exposure.** The design narrative outpaced implementation. Interviewers cannot reproduce latency or quality claims.
- **Recommendation.** Publish the real paths, synthetic walkthrough, benchmark manifest, limitations, trade-offs and a failure trace. Align Mapper and Megatron naming.
- **Alternative.** A video is quick to consume but cannot replace inspectable artifacts.
- **Expected impact.** Make the project credible in a technical interview.
- **Acceptance.** A fresh reviewer reproduces one success, one abstention and one outage. Every numeric performance claim points to a versioned report.

## F24

**Independent column choices miss entity and slot context** — Medium · P3 · R · 4–8 engineer-days

[decision.py:191–220,380–393](../backend/services/decision.py#L191) · [llm_service.py:418–435](../backend/services/llm_service.py#L418) · [target_schema.json:202–204,1444–1446,1492–1494,1756–1758,6310–6312](../target_schema.json#L202)

**Inspection points.** `decide_bulk`, `decide_with_pipeline` and `build_llm_prompt`.

- **Current behavior.** The ranker sees one profile at a time. Distinct fields share descriptions, and overlapping entity names are present.
- **Root cause and exposure.** No explicit file context or slot consistency check. Confusion is plausible, but the actual error rate is unknown.
- **Recommendation.** Test reviewer-provided entity context and ordinal-preserving reranking. Flag collisions first. Retain only measured gains.
- **Alternative.** A global assignment solver is attractive only when cardinality rules are known. Manual review is safer for irreducible ambiguity.
- **Expected impact.** Potentially reduce same-family mistakes without guessing business rules.
- **Acceptance.** On a locked context slice, improve paired exact-slot correctness with a positive lower confidence bound, no safety regression and acceptable cost. Otherwise keep review.
