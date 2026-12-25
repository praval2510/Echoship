# 08 · Containment and reliability plan

**Do not publish a shared deployment in its current form.** The tracked example includes a credential-bearing URI. Its present validity, exposure to third parties and any resulting activity are unknown. This review did not connect to that service or alter credentials.

## Immediate owner actions after discovery

1. Revoke the exposed credential or rotate it with an explicit cutoff. Identify any distinct historical credential and retire it too. Check authentication, database and network access logs over the possible exposure period. Preserve evidence privately. Restrict network access and grant only the required database permissions.
2. Replace example values with inert placeholders, restore the ignore rule, scan the complete history and distribution artifacts, activate secret checks, and coordinate any necessary history cleanup with clone owners. Deleting a file from HEAD does not invalidate copies. See [GitHub remediation guidance](https://docs.github.com/en/code-security/secret-scanning/working-with-secret-scanning-and-push-protection/remediating-a-leaked-secret).
3. Restore certificate verification for both clients and configure a trusted CA when necessary. Verify the model revision offline before startup. [Requests TLS documentation](https://requests.readthedocs.io/en/latest/user/advanced/) explains the verification behavior. Never print configuration values in readiness or errors.
4. Until F01–F11, F16 and F21 close, restrict trials to an isolated local environment with new credentials and synthetic data. Avoid the all-interface development command in `README.md:154`. Rotation and repository remediation require separate action outside this analysis-only review.

## Threat model and authorization tests

The browser, file contents, imported labels, stored metadata and provider output are untrusted. The server owns review state, scoped policy and catalogue membership. A network boundary alone cannot ensure tenant isolation. Apply [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) to every entry point.

| Principal | Allowed operations | Negative checks |
|---|---|---|
| Anonymous | Minimal liveness only in shared mode | Deny profile, map, review, lists, history, stats, cache and writes |
| Reviewer | Profile, map, view schema, manage own or explicitly assigned reviews, propose feedback and export within membership | A tenant string cannot change scope. Reject another user's unassigned review, another tenant's ID and stale edits |
| Steward | Reviewer operations plus scoped memory changes, training approval, history and scoped statistics | Cannot change another tenant, grant self global status or promote arbitrary schema IDs |
| Operator | Health, redacted aggregate metrics and authorized cache invalidation | No routine access to content. Schema migrations use an audited offline command with backup and dry run |

Prefer existing identity infrastructure with verified issuer, audience, expiry and server-side membership. A controlled demo can bind one local workspace and disable unrelated administration. Limit origins to actual UI hosts. Use CSRF protection when using cookies. Verify authentication separately from CORS. Filter database queries by tenant and ownership on the server. Use scoped dictionaries and vector indexes before retrieval. Post-filtering global top-k can both expose candidates and starve the authorized set.

## Data handling boundaries

- **Ingress.** Preserve UTF-8 and BOM handling explicitly. Do not silently replace ambiguous header bytes. Validate file type and workbook expansion, field limits, finite ratios, enumerated actions and bounded lists. Proposed starting caps for synthetic profiling are 5 MiB and 200 columns. Tune from measured files. Give imports a separate row and expanded-byte budget. See [OWASP upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html).
- **Storage.** Minimize saved content. Discard uploaded rows after profiling. Restrict temporary file permissions and sweep orphaned files. Start with 24-hour abandoned-session expiry and 30-day diagnostic retention as proposals only. Agree task, audit, backup and deletion policies with the owner. Purge retired examples from caches, vectors and derived datasets.
- **Egress.** Normal mapping prompts omit raw values, a useful property. Header text, profile statistics and prior source names can still be sensitive. Deny external calls by default until a tenant allows those fields and a provider policy. [OpenRouter documents provider-specific retention](https://openrouter.ai/docs/guides/privacy/provider-logging). Verify the selected route. Do not infer regulatory compliance from a setting or from the healthcare vocabulary.
- **Presentation.** Use text-bound rendering and attached handlers throughout. Add a restrictive content policy after removing inline events. Follow [OWASP output guidance](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html). For CSV use a standards-aware writer and explicit machine-interchange versus spreadsheet handling. Protect leading control and formula characters or block unsafe spreadsheet export. [OWASP describes CSV consumer differences](https://owasp.org/www-community/attacks/CSV_Injection). Preserve original source identity separately.
- **Diagnostics.** Replace request-body echoes, raw content prints, temporary paths and tracebacks with stable public errors and a correlation ID. Limit even internal logging to an allowlist. Task lookups should distinguish invalid identifiers, absent objects and backend failure without exposing foreign existence.

## Failure policy

| Condition | Immediate behavior | Recovery evidence |
|---|---|---|
| Invalid input, unknown target, invalid state | 422 for content or 409 for state. No side effects | Field-safe errors and unchanged revisions |
| DB unavailable | Shared review writes and finalization unavailable, return 503. Optional explicitly labeled stateless schema preview only | Check connectivity, commit status and idempotency key before retry |
| Embeddings unavailable | Lexical candidates only if catalogue is verified. Disable automated acceptance for degraded cases | Expose capability flag and run a known-query smoke test before restoring |
| Index build fails or memory revision behind | Bypass stale memory. Durable edits stay committed with refresh pending | Rebuild from active scoped rows, check manifest, publish atomically |
| Provider failure | Bound retries for transient errors, honor feasible Retry-After, skip retries for auth/validation failures. Open circuit and show review | One bounded half-open probe, then close on success or back off |
| Lost finalization response | Reuse the same operation key and return the committed artifact | Confirm one audit trail and no duplicate learning |
| Exporter down | Bound the queue and drop diagnostic samples with a counter. Preserve required business audit in the commit | Alert on dropped telemetry and reconcile usage |

Do not claim offline database operation on a failed startup. Use separate liveness and capability readiness checks. The [failure diagram](diagrams/error-handling.md) specifies the proposed transitions. P0 tests must run against synthetic tenants and mocks, with transactional tests against disposable local infrastructure.
