# 02 · Architecture as executed

[System diagram](diagrams/current-architecture.md) · [Data flow](diagrams/data-flow.md) · [LLM path](diagrams/llm-execution.md)

One browser application communicates with one FastAPI application. There are 22 declared HTTP routes. The MongoDB database is durable. Tables, models, response cache, rate counters and active review sessions live in process memory. There is no durable queue or autonomous loop.

## Repository coverage

| Files examined | Responsibility and evidence |
|---|---|
| `README.md`, `SYSTEM_ARCHITECTURE.md`, `Image/Architecture-Diagram.png` | Setup, stated design, visual component boundaries. The PNG labels rebuilds asynchronous. Calls in `backend/main.py:304–318,467–473` are inline |
| `.gitignore`, `env.example`, `requirements.txt` | Secret handling, local defaults and 13 dependency declarations |
| `backend/__init__.py:1–19`, `backend/config.py:15–105` | Import-time TLS behavior, dotenv, model, thresholds and quotas |
| `backend/main.py:46–581`, `backend/models.py:16–270` | Routes, lifecycle, globals, Pydantic data structures and untyped nested dictionaries |
| `backend/services/__init__.py`, `ingestion.py:14–52`, `profiler.py:19–117` | Empty package initializer, CSV preview and sampled statistics |
| `decision.py:18–393`, `heuristics.py:21–219` | Active decision policy and separate unused weighted ranker |
| `memory.py:36–482`, `vector_store.py:21–142` | Mongo adapters, grouped table and local memory vectors |
| `target_schema.py:26–321`, `target_schema.json:1–11972` | Catalogue, target embeddings, lookup and missing-field logic |
| `llm_service.py:33–691`, `training.py:16–292` | Request management, inline prompts, parsing, scoring and label import |
| `frontend/index.html:1–end`, `frontend/app.js:5–742`, `frontend/style.css:1–end` | Four screens, local state, API calls, confidence styling and responsive layout |

All 24 tracked files are covered. No tracked tests, sample input crosswalks, CI workflows, lockfile, container specification, infrastructure definitions or evaluation corpus appeared in the inventory. The README links to external media. Those assets are outside the checkout and were not used as implementation evidence.

## Boot and state ownership

`backend/__init__.py` runs before service imports. Startup in `backend/main.py:91–126` loads JSON, queries all active MongoDB memory, groups rows, builds memory vectors if available, then embeds every target. A missing FAISS import yields empty memory search. The target model is still needed. A MongoDB read error can stop startup. `GET /` at 408–410 is a static response after startup. It does not check continued dependency health.

`main.py:75–84` and `memory.py:32–52` maintain different client handles. Service modules own the globals actually queried. The main module also holds references, some left behind on rebuild. In particular, search reads `vector_store._FAISS_INDEX`, so a stale main reference alone does not prove stale search within one process. Worker-to-worker invalidation is absent.

## Route map and lifecycle

| Routes | Source in `backend/main.py` | Behavior |
|---|---|---|
| POST `/upload/`, `/profile/`, `/map/` | 133–155 | Preview returns sample rows. The UI skips preview, posts CSV to profile and resubmits profiles as JSON to map |
| POST `/feedback/`, GET `/history/`, `/memory/stats/`, POST `/llm/clear-cache/` | 162–245 | Feedback verifies name then inserts. History and stats enumerate active memory. Cache clear affects this process |
| POST `/review/start/`, `/review/submit/`, `/review/finalize/` | 252–348 | Client sends mappings back to create a UUID session. Submit replaces corrections. Finalize stores corrections, returns rows and deletes the session |
| POST `/train/ingest/` | 355–386 | Writes a temporary file, predicts each row, appends mismatches, rebuilds and attempts cleanup |
| GET `/targets/`, `/` | 393–410 | Sends all field definitions except datatype, plus a static health endpoint |
| GET `/memory/list/`, POST `/api/normalize-data/`, `/memory/commit/` | 417–481 | Lists active, disabled or all rows. Normalization rewrites JSON and database. Commit applies queued changes |
| POST `/tasks/save/`, GET `/tasks/list/`, GET/DELETE `/tasks/{id}/`, PUT `/tasks/{id}/status/` and `.../update/` | 492–581 | Task snapshots are separate documents. Resume starts a new session. The save handler posts a new task even after resume |

## What happens to a column

1. The browser loads all targets and calls profile → map → start (`frontend/app.js:62–84,108–150`). Sampling takes the first 50 rows after the whole upload is decoded. The browser controls the second and third request bodies.
2. `decide_bulk` iterates sequentially. A normalized schema hit returns 0.95 before memory. An exact same-tenant active mapping to a known target also returns 0.95. A conflicting prior correction cannot override the first exit.
3. Otherwise the engine gets a fuzzy match, top ten global memory records and top ten schema results. Both searches execute. It merges by normalized name, adds heuristic signals, and may ask the model. Details are in [04](04-ai-engineering-audit.md).
4. `create_decision` emits up to five resolved candidates. The service appends missing required targets as fake source rows. The UI displays a percent, proposed name and actions, omitting decision and explanation. Green begins at 0.8 (`app.js:50–54,153–177`, `style.css:414–416`), where the backend still expects review.
5. Only corrections from this review route enter memory. Download is assembled locally. A saved task stores names, actions and explanations but loses candidates. Completion is a separate button (`app.js:568–683`).

## Documentation discrepancies to correct

`SYSTEM_ARCHITECTURE.md:164,173,251,260,325–329` overstates audit coverage, cosine search, constant-time lookup, approximate search, latency, tenant isolation and database fallback. A DataFrame mask scans rows. Flat L2 is exhaustive. Schema cosine is a different search. The PNG's serial no-hit arrows obscure the unconditional pair of retrievals after early exits. `README.md:139` understates the no-key path, which can still use embeddings. No measured latency is available. See F03, F11, F14, F19 and F23.

## Verification record

Python 3.12.14 parsed all 14 modules with `ast.parse`. Node's `--check` accepted the browser script. The checks below executed selected function definitions in memory with the real Pydantic models (2.14.2), pandas 3.0.1 and NumPy 2.3.5. Decorators, application imports and startup were bypassed. The review runtime lacked several application packages. These are isolated logic checks, not HTTP integration tests or a deployment benchmark.

| Probe | Inputs and isolation | Observed outcome |
|---|---|---|
| A | `read_csv_preview` and `profile_columns` on rows `a,b,0,` and `c,d,1,NY` with headers `Plan ID,Plan ID,Flag,City` | Preview names normalize, row keys retain case. The first ID disappears, flag is numeric and city null ratio is 0 |
| B | Real target models, `get_required_fields`, `MappingRequest(profiles=[])` | Ten fields selected. Omitted tenant became an empty string |
| C | Actual decision, prompt, parser and confidence functions. No memory. Stub target results `location_npi` 0.70, `practitioner_npi` 0.50. Stub API returned an unknown name at 0.99 for numeric `NPI` | First candidate became `auto_approved` at 0.99. The signature-compatible retrieval stub received `number` as samples and empty dtype |
| D | Same fixture, first name at 0.82, then null confidence | First became 0.97 and auto-approved. Null raised TypeError |
| E | Real `create_decision` at 0.2 for location NPI, real required-field pass, in-memory session with no corrections, direct `finalize_review` without submit | Ten approved rows including the rejected suggestion and nine blank sources. No database calls were necessary |

The stub scores are chosen test inputs. No live database, credentials, model download, or paid inference was used. No sensitivity to real workloads, exploitability, service availability or benchmark performance is inferred from these checks.
