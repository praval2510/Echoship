# 01 · What Megatron actually does

**The product is a human-reviewed crosswalk for provider roster files.** A submitting organization calls a column something like `NPI`. An analyst must decide whether that means the parent organization, facility, practitioner, or a location mentioned in an exclusion rule. The deliverable is a CSV of column associations. The repository does not transform the underlying rows, resolve individual providers, verify an identifier against a registry, or write records to a health plan.

The domain comes from [the schema](../target_schema.json) lines 3–35 and 200–204, 1754–1758, 6308–6312. The UI calls the product Mapper. The original submission and later documentation commits (`836295b`, `e4e51c5`, `ce6fecb`) support the interpretation of a hackathon prototype. They do not establish production use, data rights, or the author's rationale for particular thresholds.

## People and success conditions

These personas are inferred from the screens and API. No interviews, usage logs, contracts or production workload are in the repository.

| Likely user | Job | Success measure to collect |
|---|---|---|
| Onboarding analyst | Turn unfamiliar headers into a usable mapping, save interrupted work, fix ambiguity | Active review minutes per correctly completed file, unresolved rows and corrections |
| Data steward | Reuse confirmed decisions within one customer and template, retire mistakes, import crosswalks | Correct reuse on later files, conflict rate, time to revoke |
| Integration engineer | Consume a stable mapping and see missing obligations before import | Round-trip fidelity, invalid target count, required gaps at final export |
| Operator or project owner | Control disclosure, model spend and service health | Unauthorized disclosures, cost per correctly completed file, recovery time |

A confidently wrong entity is plausibly costlier than an extra review. Treat that as a working assumption until a steward assigns error costs. A useful objective is **maximize work safely removed at an agreed error ceiling**. A high match rate alone rewards guessing.

## What the entire catalogue tells us

A complete JSON scan at `ce6fecb` found 1,995 records and 1,995 unique names after the application's strip, lowercase and space-to-underscore rule. Each has exactly four keys. None supplies `datatype`. Five descriptions are boolean false (lines 1925, 1931, 1937, 1943, 1967). Numeric final underscore tokens occur on 1,432 names. That count describes spelling, not proven interchangeability of slots.

| Category | Fields | Why it matters |
|---|---:|---|
| Request | 12 | File and action metadata can be supplied outside a source column |
| Organization | 280 | Entity and billing/contact fields can be confused |
| Location | 759 | Physical and correspondence addresses are distinct |
| Practitioner | 525 | Individual identity can conflict with organization identity |
| Role | 360 | Relationships and effective dates need context |
| Provider network | 59 | Network-level obligations use a different marker |
| **Total** | **1,995** | A small exact-search catalogue with a difficult semantic tail |

`required` contains 1,979 strings `false`, ten `true`, five `Y` and one `Y (Pract & Role)`. Only the ten literal true strings activate today's rule. Treat the other six as unresolved business semantics until the owner confirms scope. The request provider type at lines 9–12 suggests conditionality. It does not prove that every location field applies to every file.

A particularly good test pair is `organization_processing_action_location_npi_1` and `..._2` at lines 1444–1445 and 1492–1493. Their descriptions match. A classifier can predict the right family and still put data in the wrong slot. Another pair, `location_city` and `location_correspondence_city`, has uneven metadata. A generic text similarity benchmark misses both properties.

## Design intent and what to keep

| Evidence | Likely motivation | Preserve and qualify |
|---|---|---|
| `decision.py:210–235,309–324` | Avoid sending easy columns to a paid model | Keep early exits, record conflicts before accepting them |
| `target_schema.py:56–112` and `vector_store.py:37–83` | Reuse semantic representations locally | Keep a field or approved mapping as the retrieval unit and a small exact baseline |
| `frontend/app.js:179–225,568–671` | Give people control and allow interruption | Retain correction, save and resume with a single durable version |
| `memory.py:84–95,258–319` | Retire prior decisions without losing history | Keep soft disable and add verifiable provenance |
| `training.py:224–287` | Spend storage on mistakes and adapt quickly | Keep comparison and import as separate actions. There is no gradient update |
| `llm_service.py:405–449` | Share just enough context to choose a field | Retain the absence of raw sample values in the normal mapping prompt |

## Questions that change the design

1. Which request types activate which obligations, which can use a default, and who may waive one? Until confirmed, show unresolved applicability and block a claim of completeness.
2. May multiple sources share a target, and may equivalent slots be permuted? Flag collisions for a reviewer. Do not impose universal one-to-one assignment.
3. Which header names and historical examples may leave a tenant's environment? Default to local suggestions on unknown policy.
4. Are historical mappings transferable across file templates? Scope to tenant, schema and template unless a steward explicitly promotes a rule.
5. What volume, review time and error severity justify a model? Collect the manual baseline in [14](14-benchmarking-strategy.md) before expanding infrastructure.

All service filenames in this review are under `backend/services/` unless a different path is given. Line numbers refer to the reviewed commit, including blank lines.
