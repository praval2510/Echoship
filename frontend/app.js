"use strict";
const $ = (id) => document.getElementById(id);
const escapeHTML = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (ch) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        ch
      ],
  );
const e = escapeHTML;
const icons = {
  map: "M4 5h5v5H4zM15 14h5v5h-5zM9 7h5a4 4 0 0 1 4 4v3M6 10v3a4 4 0 0 0 4 4h5",
  schemas: "M3 4h18v16H3zM3 9h18M10 9v11M3 14h18",
  training: "M2 9l10-5 10 5-10 5zM6 11v6q6 5 12 0v-6M22 9v8",
  memory: "M4 6c0-5 16-5 16 0s-16 5-16 0v12c0 5 16 5 16 0V6M4 12c0 5 16 5 16 0",
  reviews: "M9 5H5v16h14V5h-4M9 3h6v4H9zM8 14l3 3 5-6",
  upload: "M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5",
  plus: "M12 5v14M5 12h14",
  arrow: "M3 12h17m-6-6 6 6-6 6",
  down: "M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4",
};
const icon = (name) =>
  `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
const pages = {
  map: "Mapping",
  schemas: "Schemas",
  training: "Training",
  memory: "Memory",
  reviews: "Reviews",
};
const option = (id, label, selected) =>
  `<option value="${e(id)}" ${id === selected ? "selected" : ""}>${e(label)}</option>`;
const table = (head, body, cls = "") =>
  `<div class="scroll"><table class="${cls}"><thead><tr>${head.map((h) => `<th>${e(h)}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>`;
const intro = (name, description, extra = "") =>
  `<div class="intro"><div><h1>${e(name)}</h1><p>${e(description)}</p></div>${extra}</div>`;
const drop = (accept, label) =>
  `<label class="drop"><span class="tile">${icon("upload")}</span><b>${e(label)}</b><small>Drop a file or click to browse · 5 MiB max</small><input type="file" name="file" aria-label="${e(label)}" accept="${accept}" required></label>`;
const displayDate = (value) => new Date(value).toLocaleString();
let boot,
  workspace,
  schemas = [],
  schema,
  template = "default",
  page = "map",
  current,
  dirty = false;
let token = "",
  busy = false,
  timer,
  memory,
  preview,
  offset = 0;
const root = () => "/api/schemas/" + schema._id;
const scoped = (path) =>
  root() + path + "?template=" + encodeURIComponent(template);
const canLeave = () =>
  !dirty || confirm("Discard unsaved changes to this draft?");
const candidates = () =>
  `<datalist id="fields">${schema.fields.map((f) => option(f.field_name, f.category || f.field_name)).join("")}</datalist>`;
function notice(msg, error = false) {
  clearTimeout(timer);
  $("notice").hidden = false;
  $("notice").className = error ? "error" : "";
  $("notice").textContent = msg;
  timer = setTimeout(() => ($("notice").hidden = true), error ? 7500 : 4000);
}
async function api(path, method = "GET", body) {
  const headers = token ? { Authorization: "Bearer " + token } : {};
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const res = await fetch(path, { method, body, headers });
  if (res.status === 401) {
    login();
    throw Error("Enter a valid access key");
  }
  if (!res.ok) throw Error((await res.json()).detail || "Request failed");
  return path.endsWith("/export") ? res.blob() : res.json();
}
async function task(fn, button) {
  if (busy) return;
  busy = true;
  const old = button?.innerHTML;
  if (button) {
    button.disabled = true;
    button.textContent = "Working…";
  }
  try {
    await fn();
  } catch (err) {
    if ($("modal").open) $("dialogError").textContent = err.message;
    else notice(err.message, true);
  } finally {
    busy = false;
    if (button?.isConnected) {
      button.disabled = false;
      button.innerHTML = old;
    }
  }
}
function login() {
  $("modal").close();
  $("page").innerHTML = "";
  $("modal").innerHTML =
    `<h2>Unlock Megatron</h2><p>Use the access key configured on your server.</p><form id="login"><label for="token">Access key</label><input id="token" autocomplete="off" type="password" required><p id="dialogError" class="error-text"></p><button class="primary">Connect</button></form>`;
  $("modal").showModal();
}
function workspaceForm() {
  return `<form id="newWorkspace"><label for="workspaceName">Workspace name</label><input name="name" id="workspaceName" maxlength="200" placeholder="e.g. Acme Operations" required>
    ${boot.provider !== "disabled" ? `<label class="check"><input type="checkbox" name="allow">Allow ${e(boot.provider)} to receive column names and target metadata</label>` : "<p class='quiet'>No column metadata is sent to an LLM.</p>"}
    <p id="dialogError" class="error-text"></p><div class="actions"><button class="primary">Create workspace ${icon("arrow")}</button></div></form>`;
}
function welcome() {
  $("page").innerHTML =
    `<div class="welcome"><div class="intro"><div><div class="overline">Getting started</div><h1>Map files to your own schema.</h1><p>Bring your standard fields, review column matches and teach Megatron how to handle the next file.</p></div></div>
  <div class="split"><section class="card"><h2>Create a workspace</h2><p>Group related schemas, reviews and training examples together.</p>${workspaceForm()}</section>
  <section class="card sample"><h2>Try a product catalogue</h2><p>Start with five target fields and a sample supplier file. No API key needed.</p>
  <div class="diagram">${[
    ["SKU", "product_id"],
    ["Item title", "product_name"],
    ["Price each", "unit_price"],
  ]
    .map(([a, b]) => `<span>${a}</span>${icon("arrow")}<span>${b}</span>`)
    .join("")}</div>
  <button id="demo">Open example ${icon("arrow")}</button></section></div></div>`;
}
async function init(workspaceId, schemaId) {
  boot = await api("/api/bootstrap");
  workspace =
    boot.workspaces.find((w) => w._id === workspaceId) || boot.workspaces[0];
  schemas = workspace
    ? await api("/api/workspaces/" + workspace._id + "/schemas")
    : [];
  const selected = schemas.find((s) => s._id === schemaId) || schemas[0];
  schema = selected ? await api("/api/schemas/" + selected._id) : null;
  template = "default";
  dirty = false;
  offset = 0;
  await go(schema ? "map" : "schemas");
}
function shell() {
  $("workspace").innerHTML =
    `<div class="overline">Workspace</div><div>${workspace ? `<select id="workspaceSelect" aria-label="Workspace">${boot.workspaces.map((w) => option(w._id, w.name, workspace._id)).join("")}</select>` : '<span class="quiet">No workspace yet</span>'}
    ${boot.admin && workspace ? `<button class="small" title="New workspace" id="new">${icon("plus")}</button>` : ""}</div>`;
  $("nav").innerHTML = Object.entries(pages)
    .map(
      ([id, label]) =>
        `<button data-page="${id}" class="${id === page ? "active" : ""}" ${!workspace || (!schema && id !== "schemas") ? "disabled" : ""}>${icon(id)}${label}</button>`,
    )
    .join("");
  $("connection").innerHTML =
    `<strong>${boot.provider === "disabled" ? "Local matching" : e(boot.provider)}</strong>${boot.semantic ? "Semantic + lexical retrieval" : boot.semantic_requested ? "Encoder unavailable · lexical only" : "Lexical retrieval"}${token ? '<br><button id="logout" class="link">Disconnect</button>' : ""}`;
  $("crumb").textContent = workspace ? pages[page] : "Setup";
  $("scope").innerHTML = schema
    ? `<span class="quiet">Target</span><select id="schemaSelect" aria-label="Target schema">${schemas.map((s) => option(s._id, s.name + " · v" + s.version, schema._id)).join("")}</select>
    <span class="quiet">Template</span><input id="template" title="Source template scopes training and reviews" aria-label="Source template" maxlength="200" value="${e(template)}">`
    : "";
}
async function go(next) {
  page = next;
  current = null;
  preview = null;
  dirty = false;
  shell();
  if (!workspace) return welcome();
  if (page === "schemas") return schemaPage();
  if (page === "map") return mappingPage();
  if (page === "training") return trainingPage();
  if (page === "memory") return memoryPage();
  if (page === "reviews") return reviewsPage();
}
function schemaPage() {
  $("page").innerHTML =
    intro(
      "Target schemas",
      "Define your standard fields. Reuse a schema name to register a new, independent version.",
    ) +
    `<div class="split"><section class="card"><h2>Register a schema</h2><p>Use a field_name column, or upload a JSON array of names or definitions.</p>
  <form id="register"><label for="schemaName">Schema name</label><input id="schemaName" maxlength="200" name="name" placeholder="e.g. Employee directory" required>
  ${drop(".csv,.xlsx,.xls,.json", "Choose CSV, Excel or JSON")}
  <small>Optional columns include description, datatype, category, required, condition and aliases separated by |.</small>
  <div class="actions between"><a href="/examples/products.csv" download>Download template</a><button class="primary">Register schema</button></div></form></section>
  <section class="card"><h2>Schema library</h2><p>Each version keeps its own training history.</p>
  ${schemas.map((s) => `<div class="metric"><small><strong>${e(s.name)} · v${s.version}</strong><br>${s.field_count} fields · ${s.required_count} obligations</small><button class="small" data-schema="${s._id}">Use</button></div>`).join("")}
  <div class="actions"><button id="example">Add healthcare example</button></div>
  ${
    boot.admin
      ? `<details><summary>Workspace settings</summary><small>Workspace ID · ${e(workspace._id)}</small>
  <p>Provider access is ${workspace.allow_llm ? "permitted" : "off"}. A mapping also needs individual opt-in before any metadata is shared.</p>
  <button class="small" id="permission">${workspace.allow_llm ? "Disable" : "Allow"} model access</button></details>`
      : ""
  }</section></div>
  ${schema ? `<section class="card"><div class="row between"><h2>${e(schema.name)} · v${schema.version}</h2><input id="search" class="search" placeholder="Find a field" aria-label="Find a field"></div><p>${schema.field_count} fields · ${schema.added} added · ${schema.removed} removed</p><div id="fieldTable"></div></section>` : ""}`;
  if (schema) showFields("");
}
function showFields(query) {
  const rows = schema.fields.filter((f) =>
    [f.field_name, f.description, f.category, ...f.aliases]
      .join(" ")
      .toLowerCase()
      .includes(query.toLowerCase()),
  );
  $("fieldTable").innerHTML = table(
    ["Field", "Type", "Category", "Requirement", "Description"],
    rows
      .map(
        (f) =>
          `<tr><td><strong>${e(f.field_name)}</strong><small>${e(f.aliases.join(", "))}</small></td><td>${e(f.datatype)}</td><td>${e(f.category)}</td><td>${e(f.condition || (f.required ? "Required" : "Optional"))}</td><td>${e(f.description)}</td></tr>`,
      )
      .join(""),
  );
}
function mappingPage() {
  $("page").innerHTML =
    intro(
      "New mapping",
      "Match incoming columns to the selected version of your target schema.",
    ) +
    `<div class="split"><section class="card"><h2>Source file</h2><p>Megatron profiles the first 50 data rows. You review each suggestion before export.</p>
    <form id="map"><label for="title">Review name</label><input id="title" name="title" maxlength="200" placeholder="Defaults to the file name">
    ${drop(".csv,.xlsx,.xls", "Choose a CSV or Excel file")}
    ${workspace.allow_llm && boot.provider !== "disabled" ? `<label class="check"><input type="checkbox" name="use_llm">Ask ${e(boot.provider)} about unresolved columns</label><small>Sends column names, inferred types and shortlisted field metadata. Cell values stay local.</small>` : ""}
    <div class="actions between">${schema.name === "Product catalogue" ? '<button type="button" id="supplier">Use sample supplier file</button>' : "<span></span>"}<button class="primary">Generate mapping ${icon("arrow")}</button></div></form></section>
    <section class="card"><div class="overline">Target schema</div><h2 class="wrap">${e(schema.name)} <span class="pill">v${schema.version}</span></h2>
    <div class="metric"><b>${schema.field_count}</b><small>Target fields</small></div><div class="metric"><b>${schema.required_count}</b><small>Required or conditional</small></div>
    <div class="metric"><b>${Object.keys(schema.categories).length}</b><small>Field groups</small></div>
    <div class="actions between"><button class="link" data-page="schemas">Browse fields</button><button class="link" data-page="training">Train mappings</button></div></section></div>`;
}
async function sample(name) {
  const res = await fetch("/examples/" + name + ".csv");
  if (!res.ok) throw Error("Sample unavailable");
  return new File([await res.blob()], name + ".csv", { type: "text/csv" });
}
async function generate(data) {
  data.set("template", template);
  if (!data.get("title")) data.set("title", data.get("file").name);
  current = await api(root() + "/runs", "POST", data);
  renderReview();
}
function trainingPage() {
  $("page").innerHTML =
    intro(
      "Train mappings",
      "Review a crosswalk before adding it to this schema version and source template.",
    ) +
    `<section class="card"><h2>Import approved examples</h2><p>Use source_field_name and target_field_name columns. Your examples become reusable rules.</p>
   <form id="train">${drop(".csv,.xlsx,.xls", "Choose a training crosswalk")}<div class="actions between"><a href="/examples/training.csv" download>Download sample training CSV</a><button class="primary">Preview changes</button></div></form></section><div id="diff"></div>`;
}
function showDiff() {
  const p = preview;
  $("diff").innerHTML =
    `<section class="card"><h2>${p.changes.length} changes from ${p.total} rows</h2>
  <p>${p.unchanged} unchanged · ${p.duplicates} duplicate · ${p.conflicts.length} conflicts · ${p.invalid_rows.length} invalid</p>
  ${p.invalid_rows.length ? `<p>Skipped rows with missing names or unknown targets — ${e(p.invalid_rows.join(", "))}</p>` : ""}
  ${p.conflicts.length ? `<p>Excluded conflicting sources — ${e(p.conflicts.join(", "))}</p>` : ""}
  ${table(["Source", "Previous target", "New target"], p.changes.map((c) => `<tr><td>${e(c.source)}</td><td>${e(c.previous || "—")}</td><td>${e(c.target)}</td></tr>`).join(""))}
  <div class="actions"><button id="commit" class="primary" ${p.changes.length ? "" : "disabled"}>Approve ${p.changes.length} changes</button></div></section>`;
}
async function memoryPage() {
  memory = await api(scoped("/memory"));
  $("page").innerHTML =
    intro(
      "Mapping memory",
      "Active rules apply only to this schema version and source template.",
    ) +
    `<section class="card"><h2>Add or update a rule</h2><p>Enter a source name and choose a registered target.</p>
  <form id="rule" class="row"><input class="search" name="source" aria-label="Source" placeholder="Source column" required maxlength="200"><input class="search" name="target" list="fields" aria-label="Target" placeholder="Target field" required><button class="primary">Save rule</button></form>${candidates()}</section>
  <section class="card"><h2>${memory.rules.length} active rules</h2>${table(["Source", "Target", "Actions"], memory.rules.map((r, i) => `<tr><td>${e(r.source)}</td><td>${e(r.target)}</td><td><button class="small" data-edit="${i}">Edit</button> <button class="small danger" data-disable="${i}">Disable</button></td></tr>`).join(""))}</section>
  <section class="card"><h2>Change history</h2>${[...memory.history]
    .reverse()
    .map(
      (h) =>
        `<details><summary>${displayDate(h.at)} · ${e(h.origin)} · ${h.changes.length} changes</summary>${h.changes.map((c) => `<p>${e(c.source)} → ${e(c.target || "Disabled")}</p>`).join("")}</details>`,
    )
    .join("")}</section>`;
}
async function reviewsPage() {
  const runs = await api(scoped("/runs") + "&skip=" + offset);
  $("page").innerHTML =
    intro(
      "Saved reviews",
      "Drafts and finalized files for this schema version and source template.",
    ) +
    `<section class="card">${runs.length ? table(["Name", "Updated", "Status", "Actions"], runs.map((r) => `<tr><td><b>${e(r.title)}</b></td><td>${displayDate(r.updated)}</td><td><span class="pill">${r.state}</span></td><td><button class="small" data-run="${r._id}">${r.state === "draft" ? "Resume" : "Open"}</button> ${r.state === "draft" ? `<button class="small danger" data-delete="${r._id}" data-rev="${r.revision}">Delete</button>` : ""}</td></tr>`).join("")) : '<div class="empty">No reviews on this page.</div>'}
   <div class="actions"><button id="prev" ${offset ? "" : "disabled"}>Previous</button><button id="next" ${runs.length === 50 ? "" : "disabled"}>Next</button></div></section>`;
}
function renderReview() {
  dirty = false;
  const run = current,
    final = run.state === "finalized";
  const stats = run.stats;
  const trace = `<details><summary>Decision details · ${stats.duration_ms} ms · ${stats.attempts.length} provider attempts</summary>
    <p>Memory revision ${run.memory_revision} · Dense retrieval ${e(stats.dense)} · Provider ${e(stats.provider)}</p>
    ${stats.attempts.map((a) => `<small>${e(a.prompt)} · ${e(a.outcome)} · ${a.duration_ms} ms · ${e(a.input_tokens ?? "?")} in / ${e(a.output_tokens ?? "?")} out · ${e(a.credits ?? "unreported")} credits</small>`).join("")}</details>`;
  if (final) {
    $("page").innerHTML =
      intro(
        run.title,
        "Finalized review · " + displayDate(run.updated),
        `<button class="primary" id="download">${icon("down")} Download CSV</button>`,
      ) +
      `<section class="card">${trace}${run.learning === "pending" ? '<p>Review saved. Learning is pending.</p><button id="promote">Apply approved learning</button>' : run.learning === "applied" ? "<p>Approved examples applied to memory.</p>" : ""}
      ${table(["Column", "Target", "Status"], run.output.map((r) => `<tr><td>${r.ordinal + 1}. ${e(r.source)}</td><td>${e(r.target || "—")}</td><td>${e(r.status)}</td></tr>`).join(""))}
      ${Object.entries(run.exceptions)
        .map(([k, v]) => `<p>Exception for ${e(k)} — ${e(v)}</p>`)
        .join("")}</section>`;
    return;
  }
  const rows = run.rows
    .map((r) => {
      const i = r.ordinal,
        a = run.actions.find((x) => x.ordinal === i);
      return `<tr><td><strong>${i + 1}. ${e(r.name)}</strong><small>${e(r.dtype)} · ${Math.round(100 * r.null_ratio)}% empty</small></td>
    <td><b>${e(r.proposal || "No selection")}</b><small>${e(r.route.replaceAll("_", " "))}</small>
    ${
      r.candidates.length
        ? `<details><summary>Evidence</summary>${r.candidates
            .map((c) => {
              const f = schema.fields.find((x) => x.field_name === c.target);
              return `<small><b>${e(c.target)}</b> · ${e(
                Object.entries(c.channels)
                  .map(([key, v]) => key + " #" + v.rank)
                  .join(", "),
              )}<br>${e(f?.description)}</small>`;
            })
            .join("")}</details>`
        : ""
    }</td>
    <td><select aria-label="Action for column ${i + 1}" id="action-${i}" data-action="${i}"><option value="">Needs review</option>
    ${r.proposal ? option("approve", "Approve suggestion", a?.action) : ""}${option("correct", "Choose target", a?.action)}${option("omit", "Leave unmapped", a?.action)}</select>
    <input list="fields" id="target-${i}" aria-label="Target for column ${i + 1}" value="${e(a?.target)}" placeholder="Search target fields" ${a?.action === "correct" ? "" : "hidden"}></td></tr>`;
    })
    .join("");
  $("page").innerHTML =
    intro(
      "Review mapping",
      "Confirm suggestions, choose another field or explicitly leave a column unmapped.",
    ) +
    `<section class="card" id="review"><div class="row between"><input id="reviewTitle" class="title" maxlength="200" aria-label="Review name" value="${e(run.title)}"><b id="count"></b></div>
    <progress class="progress" max="${run.rows.length}" id="progress"></progress>${trace}
    ${table(["Source column", "Suggestion", "Your decision"], rows, "mapping")}${candidates()}
    <div id="obligations"></div>
    <label class="check"><input type="checkbox" id="learn" ${run.learn ? "checked" : ""}>Learn confirmed mappings for this template, replacing earlier rules. Duplicate headers are skipped.</label>
    <div class="actions"><button id="save">Save draft</button><button class="primary" id="finalize">Finalize review</button></div></section>`;
  updateReview();
}
function collect() {
  const actions = [],
    exceptions = Object.create(null);
  for (const r of current.rows) {
    const i = r.ordinal,
      action = $("action-" + i).value;
    if (action)
      actions.push({
        ordinal: i,
        action,
        target: action === "correct" ? $("target-" + i).value.trim() : null,
      });
  }
  document.querySelectorAll("[data-exception]").forEach((el) => {
    if (el.value.trim()) exceptions[el.dataset.exception] = el.value.trim();
  });
  return {
    title: $("reviewTitle").value,
    revision: current.revision,
    actions,
    exceptions,
    learn: $("learn").checked,
  };
}
function updateReview() {
  const body = collect(),
    names = new Set(schema.fields.map((f) => f.field_name));
  const resolved = body.actions.filter(
    (a) => a.action !== "correct" || names.has(a.target),
  );
  const mapped = resolved
    .map((a) =>
      a.action === "approve" ? current.rows[a.ordinal].proposal : a.target,
    )
    .filter(Boolean);
  const missing = schema.fields.filter(
    (f) => (f.required || f.condition) && !mapped.includes(f.field_name),
  );
  $("progress").value = resolved.length;
  $("count").textContent =
    resolved.length + " of " + current.rows.length + " resolved";
  $("obligations").innerHTML =
    (mapped.length !== new Set(mapped).size
      ? "<p>Multiple source columns share a target. Check that this is intentional.</p>"
      : "") +
    (missing.length
      ? `<p>Resolve these fields or record why each is excluded.</p>`
      : "") +
    missing
      .map(
        (f) =>
          `<label class="blocker">${e(f.field_name)} · ${e(f.condition || "Required")}<input data-exception="${e(f.field_name)}" maxlength="200" value="${e(body.exceptions[f.field_name] || current.exceptions[f.field_name] || "")}" placeholder="Reason for exception"></label>`,
      )
      .join("");
}
async function save(final) {
  const body = collect();
  if (!body.title.trim()) throw Error("Enter a review name");
  const valid = new Set(schema.fields.map((f) => f.field_name));
  if (body.actions.some((a) => a.action === "correct" && !valid.has(a.target)))
    throw Error("Choose an existing target for every correction");
  if (final && body.actions.length !== current.rows.length)
    throw Error("Resolve every column before finalizing");
  if (
    final &&
    [...document.querySelectorAll("[data-exception]")].some(
      (x) => !x.value.trim(),
    )
  )
    throw Error("Resolve required fields or supply exception reasons");
  if (
    final &&
    !confirm("Finalize these decisions? The exported mapping will be locked.")
  )
    return;
  current = await api(
    root() + "/runs/" + current._id + "?final=" + final,
    "PUT",
    body,
  );
  renderReview();
  if (final && current.learning === "pending") await promote();
  notice(final ? "Review finalized" : "Draft saved");
}
async function promote() {
  await api(root() + "/runs/" + current._id + "/learn", "POST");
  current.learning = "applied";
  renderReview();
}
async function download() {
  const url = URL.createObjectURL(
    await api(root() + "/runs/" + current._id + "/export"),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = "mapping-" + current._id.slice(0, 8) + ".csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function register(data) {
  const created = await api(
    "/api/workspaces/" + workspace._id + "/schemas",
    "POST",
    data,
  );
  await init(workspace._id, created._id);
}
async function editRule(source, target) {
  await api(root() + "/memory", "PUT", {
    revision: memory.revision,
    template,
    source,
    target,
  });
  await memoryPage();
  notice("Mapping memory updated");
}
document.addEventListener("submit", (event) => {
  event.preventDefault();
  const form = event.target,
    data = new FormData(form);
  task(async () => {
    switch (form.id) {
      case "login":
        token = $("token").value.trim();
        $("modal").close();
        return init();
      case "newWorkspace": {
        const w = await api("/api/workspaces", "POST", {
          name: data.get("name"),
          allow_llm: data.has("allow"),
        });
        $("modal").close();
        return init(w._id);
      }
      case "register":
        return register(data);
      case "map":
        return generate(data);
      case "rule":
        return editRule(data.get("source"), data.get("target"));
      case "train":
        data.set("template", template);
        preview = await api(root() + "/training", "POST", data);
        return showDiff();
    }
  }, event.submitter);
});
document.addEventListener("input", (event) => {
  const el = event.target;
  if (el.id === "search") showFields(el.value);
  if (el.closest("#review")) dirty = true;
});
document.addEventListener("change", (event) => {
  const el = event.target;
  if (el.type === "file" && el.files.length) {
    el.closest(".drop").querySelector("b").textContent = el.files[0].name;
    if (el.form.id === "train") {
      preview = null;
      $("diff").innerHTML = "";
    }
  }
  if (el.dataset.action !== undefined)
    $("target-" + el.dataset.action).hidden = el.value !== "correct";
  if (el.closest("#review") && !el.hasAttribute("data-exception"))
    updateReview();
  if (["schemaSelect", "workspaceSelect", "template"].includes(el.id)) {
    if (busy || !canLeave()) return shell();
    task(async () => {
      if (el.id === "workspaceSelect") return init(el.value);
      if (el.id === "schemaSelect") return init(workspace._id, el.value);
      template = el.value.trim() || "default";
      offset = 0;
      if (!current && (page === "map" || page === "training")) {
        el.value = template;
        preview = null;
        if ($("diff")) $("diff").innerHTML = "";
        return;
      }
      return go(page);
    });
  }
});
document.addEventListener("click", (event) => {
  const b = event.target.closest("button");
  if (!b || (b.type === "submit" && b.form)) return;
  const d = b.dataset;
  task(
    async () => {
      if (d.page) {
        if (canLeave()) {
          offset = 0;
          await go(d.page);
        }
        return;
      }
      if (d.schema) return init(workspace._id, d.schema);
      if (d.run) {
        current = await api(root() + "/runs/" + d.run);
        page = "map";
        shell();
        return renderReview();
      }
      if (d.delete && confirm("Delete this draft?")) {
        await api(
          root() + "/runs/" + d.delete + "?revision=" + d.rev,
          "DELETE",
        );
        return reviewsPage();
      }
      if (d.edit !== undefined) {
        const r = memory.rules[d.edit];
        $("rule").elements.source.value = r.source;
        $("rule").elements.target.value = r.target;
        $("rule").elements.target.focus();
        return;
      }
      if (d.disable !== undefined && confirm("Disable this rule?"))
        return editRule(memory.rules[d.disable].source, null);
      switch (b.id) {
        case "new":
          if (!canLeave()) return;
          $("modal").innerHTML =
            `<h2>New workspace</h2><p>Start an independent schema library.</p>${workspaceForm()}<button class="link" id="close">Cancel</button>`;
          return $("modal").showModal();
        case "close":
          return $("modal").close();
        case "logout":
          if (canLeave()) location.reload();
          return;
        case "demo": {
          const w = await api("/api/workspaces", "POST", {
            name: "Catalogue demo",
            allow_llm: false,
          });
          workspace = w;
          const data = new FormData();
          data.set("name", "Product catalogue");
          data.set("file", await sample("products"));
          return register(data);
        }
        case "permission": {
          if (
            !workspace.allow_llm &&
            !confirm(
              "Allow this workspace to share header names, inferred types and target metadata with the configured provider on opted-in runs?",
            )
          )
            return;
          const policy = await api(
            "/api/workspaces/" + workspace._id + "/model-permission",
            "PUT",
            { allow_llm: !workspace.allow_llm },
          );
          workspace.allow_llm = policy.allow_llm;
          schemaPage();
          $("permission").closest("details").open = true;
          notice("Workspace model access updated");
          return;
        }
        case "example": {
          const data = new FormData();
          data.set("name", "Healthcare providers");
          data.set("example", "true");
          return register(data);
        }
        case "supplier": {
          const data = new FormData();
          data.set("file", await sample("supplier"));
          return generate(data);
        }
        case "commit":
          if (!preview) return;
          await api(root() + "/training/" + preview._id + "/commit", "POST", {
            revision: preview.revision,
          });
          notice("Approved training examples saved");
          return go("memory");
        case "save":
          return save(false);
        case "finalize":
          return save(true);
        case "download":
          return download();
        case "promote":
          return promote();
        case "prev":
          offset = Math.max(0, offset - 50);
          return reviewsPage();
        case "next":
          offset += 50;
          return reviewsPage();
      }
    },
    b.id === "new" || d.page ? null : b,
  );
});
window.addEventListener("beforeunload", (event) => {
  if (dirty) {
    event.preventDefault();
    event.returnValue = "";
  }
});
$("modal").addEventListener("cancel", (event) => {
  if ($("login")) event.preventDefault();
});
task(() => init());
