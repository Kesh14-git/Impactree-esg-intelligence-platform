/* Impactree ESG frontend — vanilla JS.
   Every call below maps to an endpoint that exists in main.py.
   Nothing on screen is hardcoded data: it all comes from the API. */

// If this page is served by the backend itself (port 8000), use same-origin URLs.
// Otherwise (Live Server, file://, another port) call the backend directly.
const API_BASE = location.port === "8000" ? "" : "http://127.0.0.1:8000";

/* ------------------------------------------------------------------ */
/* Helpers                                                             */
/* ------------------------------------------------------------------ */

const $ = (id) => document.getElementById(id);

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
}

function errorText(data, status) {
  const detail = data && data.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((d) => `${(d.loc || []).join(".")}: ${d.msg}`).join("; ");
  }
  return `Request failed with status ${status}.`;
}

async function api(path, options = {}) {
  const method = options.method || "GET";
  let response;
  try {
    response = await fetch(API_BASE + path, options);
  } catch (e) {
    throw new Error(
      `Cannot reach the backend at ${API_BASE || location.origin}. ` +
      `Start it with uvicorn and check CORS (see README).`
    );
  }

  let data = null;
  try { data = await response.json(); } catch (e) { /* non-JSON body */ }

  if (!response.ok) {
    if (response.status === 404 && data && data.detail === "Not Found") {
      throw new Error(`Endpoint not available: ${method} ${path} (404).`);
    }
    throw new Error(errorText(data, response.status));
  }
  return data;
}

function postJson(path, body) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}

function loading(el, text = "Working…") {
  el.innerHTML = `<div class="msg loading">${esc(text)}</div>`;
}

function showError(el, error) {
  el.innerHTML = `<div class="msg error">${esc(error.message)}</div>`;
}

function isPrimitive(v) {
  return v === null || ["string", "number", "boolean"].includes(typeof v);
}

function cell(v) {
  if (v === null || v === undefined) return "";
  return typeof v === "object" ? JSON.stringify(v) : String(v);
}

function pill(text) {
  const t = String(text ?? "");
  let cls = "";
  if (/fail|error|conflict|missing|not_found/i.test(t)) cls = "bad";
  else if (/running|not_determined|idle/i.test(t)) cls = "warn";
  return `<span class="pill ${cls}">${esc(t)}</span>`;
}

/* Table from an array of objects. `cols` optional; otherwise all keys. */
function table(rows, cols) {
  if (!rows || !rows.length) return `<div class="msg warn">No records returned.</div>`;
  const keys = cols || [...new Set(rows.flatMap((r) => Object.keys(r || {})))];
  const head = keys.map((k) => `<th>${esc(k)}</th>`).join("");
  const body = rows.map((r) =>
    `<tr>${keys.map((k) => {
      const v = r ? r[k] : "";
      return `<td>${k === "status" ? pill(v) : esc(cell(v))}</td>`;
    }).join("")}</tr>`
  ).join("");
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}

function kv(obj) {
  const entries = Object.entries(obj).filter(([, v]) => isPrimitive(v));
  if (!entries.length) return "";
  return `<dl class="kv">${entries.map(([k, v]) =>
    `<dt>${esc(k)}</dt><dd>${esc(cell(v))}</dd>`).join("")}</dl>`;
}

function rawJson(obj) {
  return `<details><summary>View raw response</summary><pre>${esc(JSON.stringify(obj, null, 2))}</pre></details>`;
}

/* Generic renderer: scalars as key/value, arrays of objects as tables,
   nested objects as their own key/value block. Raw JSON always available. */
function renderResult(data) {
  if (Array.isArray(data)) {
    return (data.length && typeof data[0] === "object" ? table(data) : `<pre>${esc(JSON.stringify(data, null, 2))}</pre>`) + rawJson(data);
  }
  if (!data || typeof data !== "object") return `<pre>${esc(String(data))}</pre>`;

  let html = kv(data);
  for (const [key, value] of Object.entries(data)) {
    if (Array.isArray(value) && value.length && typeof value[0] === "object") {
      html += `<h3>${esc(key)}</h3>${table(value)}`;
    } else if (value && typeof value === "object" && !Array.isArray(value)) {
      html += `<h3>${esc(key)}</h3>${kv(value)}`;
    }
  }
  return html + rawJson(data);
}

function num(id) {
  const v = $(id).value.trim();
  return v === "" ? undefined : Number(v);
}
function txt(id) {
  const v = $(id).value.trim();
  return v === "" ? undefined : v;
}

/* ------------------------------------------------------------------ */
/* Navigation                                                          */
/* ------------------------------------------------------------------ */

$("nav").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-section]");
  if (!btn) return;
  document.querySelectorAll("#nav button").forEach((b) => b.classList.toggle("active", b === btn));
  document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === btn.dataset.section));
  if (btn.dataset.section === "dashboard") loadDashboard();
});

$("em-tabs").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-tab]");
  if (!btn) return;
  document.querySelectorAll("#em-tabs button").forEach((b) => b.classList.toggle("active", b === btn));
  document.querySelectorAll("#emissions .tab").forEach((t) => t.classList.toggle("active", t.id === btn.dataset.tab));
  if (btn.dataset.tab === "em-factors") loadFactors();
});

/* ------------------------------------------------------------------ */
/* Dashboard: GET /health, /agents, /logs                              */
/* ------------------------------------------------------------------ */

async function loadDashboard() {
  const healthEl = $("health-out");
  const agentsEl = $("agents-out");
  const logsEl = $("logs-out");
  [healthEl, agentsEl, logsEl].forEach((el) => loading(el, "Loading…"));
  $("api-base").textContent = API_BASE || location.origin;

  const [health, agents, logs] = await Promise.allSettled([
    api("/health"), api("/agents"), api("/logs"),
  ]);

  if (health.status === "fulfilled") {
    $("api-dot").className = "dot ok";
    $("api-text").textContent = "Backend connected";
    healthEl.innerHTML = kv(health.value);
  } else {
    $("api-dot").className = "dot bad";
    $("api-text").textContent = "Backend unreachable";
    showError(healthEl, health.reason);
  }

  if (agents.status === "fulfilled") {
    const list = agents.value.agents || [];
    agentsEl.innerHTML =
      `<p class="hint">Total agents: ${esc(agents.value.total_agents)}</p>` +
      table(list.map((a) => ({ name: a.name, status: a.status, description: a.description })));
  } else showError(agentsEl, agents.reason);

  if (logs.status === "fulfilled") {
    const all = logs.value.logs || [];
    if (!all.length) {
      logsEl.innerHTML = `<div class="msg">No executions logged yet. Logs appear after you run a calculation, check or report.</div>`;
    } else {
      const recent = all.slice(-10).reverse().map((l) => ({
        timestamp: l.timestamp, agent: l.agent_name, status: l.status,
        duration_ms: l.duration_ms, error: l.error,
      }));
      logsEl.innerHTML =
        `<p class="hint">Showing latest ${recent.length} of ${esc(logs.value.total_logs)} logs</p>` + table(recent);
    }
  } else showError(logsEl, logs.reason);
}

$("refresh-dashboard").addEventListener("click", loadDashboard);

/* ------------------------------------------------------------------ */
/* Upload: POST /documents/upload                                      */
/* ------------------------------------------------------------------ */

$("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("upload-out");
  const file = $("upload-file").files[0];
  if (!file) return;

  const form = new FormData();
  form.append("file", file);
  loading(out, `Uploading and processing ${file.name}… this can take a while for the first upload (embedding model loads).`);

  try {
    const data = await api("/documents/upload", { method: "POST", body: form });
    let html = `<div class="msg">${esc(data.message)}</div>`;

    if (data.document) html += kv({ file: data.document.original_filename });
    if (data.rag_indexing) html += `<h3>Search indexing</h3>` + kv(data.rag_indexing);

    const evidence = data.evidence && data.evidence.evidence;
    if (Array.isArray(evidence)) {
      html += `<h3>Extracted evidence (${evidence.length} records)</h3>` +
        table(evidence, ["metric", "value", "unit", "year", "facility", "source_type", "source_reference"]);
    }
    out.innerHTML = html + rawJson(data);
  } catch (error) {
    showError(out, error);
  }
});

/* ------------------------------------------------------------------ */
/* Search: GET /rag/search and POST /questionnaire/map                 */
/* ------------------------------------------------------------------ */

$("rag-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("rag-out");
  const params = new URLSearchParams({ question: $("rag-question").value.trim() });
  if ($("rag-year").value) params.set("year", $("rag-year").value);
  if ($("rag-facility").value.trim()) params.set("facility", $("rag-facility").value.trim());
  if ($("rag-topk").value) params.set("top_k", $("rag-topk").value);

  loading(out, "Searching…");
  try {
    out.innerHTML = renderResult(await api(`/rag/search?${params}`));
  } catch (error) { showError(out, error); }
});

$("map-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("map-out");
  loading(out, "Mapping question to evidence…");
  try {
    const data = await postJson("/questionnaire/map", { question: $("map-question").value.trim() });
    out.innerHTML = renderResult(data);
  } catch (error) { showError(out, error); }
});

/* ------------------------------------------------------------------ */
/* Emissions                                                           */
/* ------------------------------------------------------------------ */

function bindScope(scopeId, wrapId) {
  const sync = () => { $(wrapId).hidden = $(scopeId).value !== "Scope 2"; };
  $(scopeId).addEventListener("change", sync);
  sync();
}
bindScope("m-scope", "m-method-wrap");
bindScope("r-scope", "r-method-wrap");
bindScope("f-scope", "f-method-wrap");

$("m-unit").addEventListener("input", () => {
  const u = $("m-unit").value.trim();
  $("m-factor-unit").value = `kg CO2e/${u || "…"}`;
});

function emissionsResult(data) {
  let html = "";
  if (data.emissions_kg_co2e !== undefined) {
    html += `<div class="msg"><strong>${esc(data.emissions_kg_co2e)} kg CO2e</strong> (${esc(data.emissions_tonnes_co2e)} tonnes CO2e)</div>`;
  }
  return html + renderResult(data);
}

// POST /calculations/emissions
$("em-manual-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("em-manual-out");
  const scope = $("m-scope").value;
  const unit = txt("m-unit");

  const body = {
    activity_data: {
      scope,
      method: scope === "Scope 2" ? $("m-method").value : undefined,
      activity: txt("m-activity"),
      quantity: num("m-quantity"),
      unit,
      year: num("m-year"),
      facility: txt("m-facility"),
    },
    emission_factor: {
      value: num("m-factor"),
      unit: `kg CO2e/${unit}`,
      source_name: txt("m-source"),
      source_reference: txt("m-ref"),
      version: txt("m-version"),
    },
  };

  loading(out, "Calculating…");
  try { out.innerHTML = emissionsResult(await postJson("/calculations/emissions", body)); }
  catch (error) { showError(out, error); }
});

// POST /calculations/emissions/registered
$("em-reg-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("em-reg-out");
  const scope = $("r-scope").value;

  const body = {
    activity_data: {
      scope,
      method: scope === "Scope 2" ? $("r-method").value : undefined,
      activity: txt("r-activity"),
      quantity: num("r-quantity"),
      unit: txt("r-unit"),
      year: num("r-year"),
      facility: txt("r-facility"),
    },
    period_type: $("r-period-type").value,
    reporting_period: txt("r-period"),
  };

  loading(out, "Looking up factor and calculating…");
  try { out.innerHTML = emissionsResult(await postJson("/calculations/emissions/registered", body)); }
  catch (error) { showError(out, error); }
});

// GET /emission-factors
async function loadFactors() {
  const out = $("factors-out");
  loading(out, "Loading factors…");
  try {
    const data = await api("/emission-factors");
    out.innerHTML = `<p class="hint">Total factors: ${esc(data.total_factors)}</p>` +
      (data.factors.length ? table(data.factors) : `<div class="msg warn">No emission factors registered yet. Register one below.</div>`);
  } catch (error) { showError(out, error); }
}
$("factors-refresh").addEventListener("click", loadFactors);

// POST /emission-factors
$("factor-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("factor-out");
  const scope = $("f-scope").value;

  const body = {
    activity: txt("f-activity"),
    scope,
    method: scope === "Scope 2" ? $("f-method").value : undefined,
    value: num("f-value"),
    unit: txt("f-unit"),
    valid_from: txt("f-from"),
    valid_to: txt("f-to"),
    source_name: txt("f-source"),
    source_reference: txt("f-ref"),
    version: txt("f-version"),
  };

  loading(out, "Registering…");
  try {
    const data = await postJson("/emission-factors", body);
    out.innerHTML = `<div class="msg">${esc(data.message)}</div>` + renderResult(data.factor);
    loadFactors();
  } catch (error) { showError(out, error); }
});

/* ------------------------------------------------------------------ */
/* Compliance: POST /compliance/check                                  */
/* ------------------------------------------------------------------ */

$("comp-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const out = $("comp-out");
  loading(out, "Checking evidence…");
  try {
    const data = await postJson("/compliance/check", { question: $("comp-question").value.trim() });
    const tone = data.status === "evidence_available" ? "" : "warn";
    let html = `<div class="msg ${tone}">${pill(data.status)} ${pill(data.compliance_conclusion)} ${esc(data.message)}</div>`;
    html += kv({ question: data.question, evidence_count: data.evidence_count });
    if (Array.isArray(data.evidence) && data.evidence.length) {
      html += `<h3>Matching evidence</h3>` + table(data.evidence);
    }
    out.innerHTML = html + rawJson(data);
  } catch (error) { showError(out, error); }
});

/* ------------------------------------------------------------------ */
/* Verification: POST /verification/check                              */
/* ------------------------------------------------------------------ */

$("verify-btn").addEventListener("click", async () => {
  const out = $("verify-out");
  loading(out, "Verifying evidence…");
  try {
    const data = await api("/verification/check", { method: "POST" });
    let html = kv({
      total_evidence_checked: data.total_evidence_checked,
      total_conflicts: data.total_conflicts,
    });

    if (!data.total_conflicts) {
      html = `<div class="msg">No conflicting values found in the checked evidence.</div>` + html;
    } else {
      html += data.conflicts.map((c) => `
        <div class="conflict">
          <h3>${esc(c.metric)} — ${esc(c.year)}, ${esc(c.facility)} (${esc(c.unit)})</h3>
          <p>${esc(c.message)}${c.requires_manual_review ? " Manual review required." : ""}</p>
          ${table(c.evidence || [])}
        </div>`).join("");
    }
    out.innerHTML = html + rawJson(data);
  } catch (error) { showError(out, error); }
});

/* ------------------------------------------------------------------ */
/*/* ------------------------------------------------------------------ */
/* Report: GET /reports/generate                                       */
/* ------------------------------------------------------------------ */

let reportText = "";

function renderMarkdown(md) {
  const lines = esc(md).split("\n");
  let html = "";
  let inList = false;
  const closeList = () => { if (inList) { html += "</ul>"; inList = false; } };

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) { closeList(); continue; }
    if (line.startsWith("## ")) { closeList(); html += `<h3>${line.slice(3)}</h3>`; }
    else if (line.startsWith("# ")) { closeList(); html += `<h2>${line.slice(2)}</h2>`; }
    else if (line.startsWith("- ")) {
      if (!inList) { html += "<ul>"; inList = true; }
      html += `<li>${line.slice(2)}</li>`;
    } else { closeList(); html += `<p>${line}</p>`; }
  }
  closeList();
  return html;
}

$("report-btn").addEventListener("click", async () => {
  const out = $("report-out");
  loading(out, "Generating report…");
  $("report-copy").disabled = true;
  $("report-download").disabled = true;

  try {
    const data = await api("/reports/generate");
    reportText = (data.report || "").trim();
    out.innerHTML = `<div class="report-doc">${renderMarkdown(reportText)}</div>`;
    $("report-copy").disabled = !reportText;
    $("report-download").disabled = !reportText;
  } catch (error) { showError(out, error); }
});

$("report-copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(reportText);
    $("report-copy").textContent = "Copied";
    setTimeout(() => ($("report-copy").textContent = "Copy text"), 1500);
  } catch (e) { alert("Copy failed. Select the text and copy it manually."); }
});

$("report-download").addEventListener("click", () => {
  const blob = new Blob([reportText], { type: "text/markdown" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "esg-report.md";
  a.click();
  URL.revokeObjectURL(a.href);
});

/* ------------------------------------------------------------------ */
loadDashboard();
