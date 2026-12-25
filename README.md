# Megatron

Map CSV and Excel column headers to a target schema you supply. Register versioned catalogues, import approved crosswalks, inspect ranked alternatives, save reviews and export a mapping CSV. The same engine works across domains. A product catalogue and the original 1,995-field healthcare schema are included as examples.

Every column requires a human decision. An optional language model can suggest a candidate or abstain. It has no permissions to approve, store rules or run tools.

## Run locally

Use Python 3.12 and a running MongoDB server. The default database is `megatron` on loopback. The API serves the UI. You do not need a separate frontend server, a model download or an API key.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --require-hashes -r requirements.lock
.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

On macOS or Linux use `.venv/bin/python` instead. Open [Megatron](http://127.0.0.1:8000/). `GET /health` reports process liveness and `GET /ready` checks MongoDB and reports the active retrieval mode. Configuration is read at startup from environment variables and an optional local `.env`. Use [env.example](env.example) for variable names. Never reuse any database credential from an earlier checkout.

**Optional container setup.** Set `MEGATRON_ADMIN_KEY` to a private random ASCII value of at least 24 characters in the shell or local `.env`. Run `docker compose up --build`. The local Compose definition creates a separate MongoDB volume and binds the app to loopback. This image includes the lexical engine. The Docker daemon is required.

## Five-minute walkthrough

1. On an empty installation click **Open example**. Alternatively, create a workspace and register [the product catalogue](frontend/examples/products.csv) in **Schemas**.
2. In **Mapping**, use the sample supplier file or upload [supplier.csv](frontend/examples/supplier.csv). Inspect the proposals for SKU and Price each. The new review is saved as a draft.
3. In **Training**, upload [training.csv](frontend/examples/training.csv). Check replacements, unknown targets and conflicting labels. Click **Approve changes**. Previews expire after one hour.
4. Map the same supplier again. Price each now resolves to `unit_price` through memory. Change the template or register a different schema version to see an independent rule set.
5. Approve, correct or explicitly omit every source. Save a draft and reopen it from **Reviews**. Resolve missing obligations or enter an exception reason. Optionally learn from these decisions. Finalize and download the CSV.

Training stores reviewed examples by normalized source name. It does not update model weights. A change replaces an existing rule for that schema version and template. The memory page exposes history and disabling. Conflicts between an exact schema match and learned rule require review. Learning after finalization is an explicit, retryable operation. If memory changed meanwhile, review and apply the intended changes manually.

## Register your own fields

Supply UTF-8 CSV, XLSX, XLS, a JSON list of names, a JSON list of objects or an object with a `fields` array. The form supplies the schema name. The server assigns the next version on changed contents under the same name. There is no implicit migration of training examples.

```json
{
  "fields": [
    {"field_id":"emp-01","field_name":"employee_id","aliases":["Emp No","Payroll code"],"datatype":"string","required":true},
    {"field_name":"start_date","category":"Employment","description":"First day on payroll","datatype":"date"}
  ]
}
```

Only `field_name` is mandatory. Optional columns are `field_id`, `aliases` (pipe-separated in spreadsheets), `description`, `category`, `datatype`, `required` and `condition`. Field IDs default to names and must be unique. Required markers accept yes/no, y/n, true/false and 1/0. Conditions are shown to reviewers and require a mapping or a recorded exception. They are never executed as code.

Training CSV or Excel accepts `source_field_name,target_field_name` or `source_column,target_field`. Use one pair per row. A source file has a header and at least one data row. Keep input under 5 MiB and 200 columns. Only the first sheet is read. Imports support up to 5,000 rows. Source profiling examines the first 50 rows. Duplicate headers retain positions and cannot silently teach a rule.

## Choose a model provider

The default is `LLM_PROVIDER=disabled`. Configure one provider per server process, restart, then enable **Schemas → Workspace settings → Allow model access** as an admin. Check the opt-in box on a particular mapping. Both permissions are required.

| LLM_PROVIDER | Protocol | Default base URL |
|---|---|---|
| `disabled` | Local only | None |
| `openai` | [OpenAI Chat Completions](https://platform.openai.com/docs/api-reference/chat/create) | `https://api.openai.com/v1` |
| `openrouter` | [OpenRouter Chat Completions](https://openrouter.ai/docs/api/reference/overview) | `https://openrouter.ai/api/v1` |
| `openai-compatible` | Custom Chat Completions server | Set `LLM_BASE_URL` explicitly |
| `anthropic` | [Anthropic Messages](https://platform.claude.com/docs/en/api/messages/create) | `https://api.anthropic.com/v1` |
| `ollama` | [Ollama Chat](https://docs.ollama.com/api/chat) | `http://127.0.0.1:11434/api` |

Set `LLM_MODEL` to a model available on that provider. Hosted endpoints require `LLM_API_KEY` and HTTPS. Keys are optional for loopback endpoints. Set a base URL without the final `/chat/completions`, `/messages` or `/chat` path. Chat Completions models must support JSON object mode and the completion limit. Unsupported capabilities or invalid output leave decisions for manual review. No cross-provider fallback occurs. Never reuse an API key after changing the endpoint to another provider.

```dotenv
LLM_PROVIDER=ollama
LLM_MODEL=your-installed-model
LLM_BASE_URL=http://127.0.0.1:11434/api
LLM_MAX_CALLS=10
LLM_DEADLINE_SECONDS=30
```

A provider receives only the unresolved source header, inferred type and shortlisted target metadata. Names and descriptions may themselves contain sensitive information. Check policy before enabling access. Provider settings and secrets are server-side only. [Provider extension guide](SYSTEM_ARCHITECTURE.md#adding-an-adapter).

## Local semantic retrieval

Install `requirements-semantic.txt` into the same environment and set `EMBEDDING_MODEL` to a trusted local Sentence Transformers directory or cached model ID. For a cached model set `EMBEDDING_REVISION` to a pinned revision. The encoder uses local files only. Missing models degrade to lexical matching. Installing optional ML packages can be large. The base locks cover the core and test stack only.

## Access and migration

With no admin key, all loopback users are administrators. Keep this mode bound to loopback and do not put a proxy in front of it. For scoped access configure a private `MEGATRON_ADMIN_KEY` and optional `MEGATRON_WORKSPACE_KEYS` containing a JSON object mapping private bearer keys to workspace IDs. Find the ID under **Schemas → Workspace settings**. Each access key must be unique and at least 24 ASCII characters. Workspace keys allow mapping, importing and editing within that workspace. This is a development access model, with no user-level role separation. Use TLS and managed identity before shared deployment.

This is a breaking v2 API. The original unscoped routes are retired. The default database is separate from the previous `mapper_db`. Existing data is untouched. To bring forward prior mappings, verify ownership, register the appropriate schema, export reviewed source/target pairs from your old system and import them through Training. Old saved tasks are not migrated automatically. Do not reuse the old example URI. Rotate any exposed historical credential and review access logs.

## Verification

```powershell
.venv\Scripts\python -m pip install --require-hashes -r requirements-dev.lock
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m evaluation.run
.venv\Scripts\ruff check backend evaluation tests
node --check frontend/app.js
```

The tests use simulated providers and an in-memory MongoDB substitute. The read-only evaluation compares local and trained behavior on synthetic catalogue, payroll, healthcare and logistics cases. It also reports results with the repeated training aliases excluded. This is a regression suite, not evidence of production accuracy.

See [architecture](SYSTEM_ARCHITECTURE.md) for implementation details and limitations. The [original engineering review](megatron-engineering-review/README.md) describes the earlier commit and future goals.
