// Healthcare Provider Fraud Detection — frontend
// On Vercel the API is same-origin (/api/*). For local dev (frontend on :8080,
// backend on :8000) we point at the local FastAPI server.
const LOCAL = ["localhost", "127.0.0.1"].includes(location.hostname) && location.port !== "8000";
const API = LOCAL ? "http://127.0.0.1:8000" : "";

const el = (id) => document.getElementById(id);
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);
const money = (n) => "$" + Number(n).toLocaleString("en-US", { maximumFractionDigits: 0 });
const num = (n) => Number(n).toLocaleString("en-US", { maximumFractionDigits: 0 });

let ALL = [];
let METRICS = {};
const FIELDS = ["n_claims", "n_patients", "n_physicians", "total_reimb", "mean_reimb",
                "inpatient_ratio", "mean_deductible", "mean_claim_days"];

async function init() {
  try {
    const [health, meta, prov] = await Promise.all([
      fetch(`${API}/api/health`).then((r) => r.json()),
      fetch(`${API}/api/meta`).then((r) => r.json()),
      fetch(`${API}/api/providers`).then((r) => r.json()),
    ]);
    paintHealth(health);
    METRICS = prov.metrics || meta.metrics || {};
    ALL = prov.providers;
    renderKpis(ALL, METRICS);
    renderTable(ALL);
  } catch (e) {
    el("txn-body").innerHTML =
      `<tr><td colspan="6" style="padding:24px;color:var(--gray)">Could not reach the API at <span class="mono">${API || location.origin}</span>. Is the backend running?</td></tr>`;
  }
}

function paintHealth(h) {
  const pill = el("ai-pill"), label = el("ai-label");
  if (h.ai_enabled) { pill.classList.add("on"); label.textContent = "Claude reasoning live"; }
  else { pill.classList.add("off"); label.textContent = "Template mode (no API key)"; }
  el("model-label").textContent = h.model_version || "—";
}

// ---------- KPIs ----------
function renderKpis(rows, m) {
  const flagged = rows.filter((r) => r.tier === "high" || r.tier === "medium").length;
  const cards = [
    { label: "Test providers", val: rows.length, sub: "held out", color: "var(--purple)" },
    { label: "Model ROC AUC", val: (m.roc_auc ?? "—"), sub: "ranking quality", color: "var(--purple)" },
    { label: "Precision @ top 50", val: m.precision_at_50 != null ? pct(m.precision_at_50, 1) + "%" : "—", sub: "review queue", color: "var(--none)" },
    { label: "Flagged high/medium", val: flagged, sub: pct(flagged, rows.length) + "% of set", color: "var(--high)" },
  ];
  el("kpis").innerHTML = cards.map((c) => `
    <div class="kpi">
      <div class="k-label">${c.label}</div>
      <div class="k-val" style="color:${c.color}">${c.val}</div>
      <div class="k-sub">${c.sub}</div>
    </div>`).join("");
}

// ---------- table ----------
function tierBadge(t) {
  const txt = { high: "HIGH", medium: "MED", low: "LOW", none: "·" }[t];
  return `<span class="badge ${t}">${txt}</span>`;
}
function actualBadge(a) {
  return a === "Yes"
    ? `<span class="badge high">FRAUD</span>`
    : `<span class="badge none">CLEAN</span>`;
}
function renderTable(rows) {
  const body = el("txn-body");
  if (!rows.length) { body.innerHTML = `<tr><td colspan="6" style="padding:20px;color:var(--gray)">No matching providers.</td></tr>`; return; }
  body.innerHTML = rows.map((r, i) => `
    <tr data-i="${i}">
      <td class="row-overall"><span style="background:var(--${r.tier})"></span></td>
      <td><span class="vendor mono">${r.provider}</span></td>
      <td class="num"><strong>${(r.score * 100).toFixed(0)}%</strong></td>
      <td>${tierBadge(r.tier)}</td>
      <td class="num">${num(r.features.n_claims)}</td>
      <td class="num">${money(r.features.reimb_per_patient)}</td>
      <td>${actualBadge(r.actual)}</td>
    </tr>`).join("");
  [...body.querySelectorAll("tr")].forEach((tr) => {
    tr.addEventListener("click", () => {
      body.querySelectorAll("tr").forEach((x) => x.classList.remove("active"));
      tr.classList.add("active");
      scoreProvider(rows[+tr.dataset.i].features, rows[+tr.dataset.i]);
    });
  });
}
document.querySelector(".txn-table thead tr").insertAdjacentHTML("afterbegin", '<th class="row-overall"></th>');

function applyFilters() {
  const tier = el("filter-tier").value, actual = el("filter-actual").value;
  renderTable(ALL.filter((r) => (!tier || r.tier === tier) && (!actual || r.actual === actual)));
}
el("filter-tier").addEventListener("change", applyFilters);
el("filter-actual").addEventListener("change", applyFilters);

// ---------- detail / score ----------
async function scoreProvider(features, known) {
  el("detail-empty").hidden = true;
  const body = el("detail-body");
  body.hidden = false;
  body.innerHTML = `<div class="detail-sub">Scoring…</div>`;
  try {
    const payload = { ...features, provider: known ? known.provider : null };
    const res = await fetch(`${API}/api/score`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then((r) => r.json());
    renderDetail(res, known);
  } catch (e) {
    body.innerHTML = `<div class="detail-sub">Scoring failed: ${e}</div>`;
  }
}

function renderDetail(res, known) {
  const rs = res.reasoning || {};
  const drivers = (res.drivers || []).map((d) => `
    <div class="reason">
      <span class="rb badge ${res.tier}">▲</span>
      <div class="rt"><span class="axis">${d.label}</span>value ${num(d.value)} &middot; weight +${d.contribution.toFixed(2)}</div>
    </div>`).join("") || `<div class="detail-sub">No single feature stands out.</div>`;

  const verdict = known
    ? `<div class="meta-line"><span>Actual label: <strong>${known.actual === "Yes" ? "FRAUD" : "CLEAN"}</strong></span><span>${known.actual === "Yes" ? "✓ true positive" : (res.tier === "high" || res.tier === "medium" ? "✗ false positive" : "✓ correctly cleared")}</span></div>`
    : "";

  const meta = rs.llm_model === "template" || !rs.llm_model
    ? `<span>reasoning: template fallback</span>`
    : `<span>model: ${rs.llm_model}</span><span>tokens: ${rs.llm_tokens}</span><span>est. cost: $${rs.llm_cost}</span>`;

  el("detail-body").innerHTML = `
    <div class="detail-head">
      <div><div class="v mono">${res.provider || "custom provider"}</div><div class="detail-sub">${res.action}</div></div>
      <div class="a">${(res.score * 100).toFixed(0)}%</div>
    </div>
    <div class="overall-chip ${res.tier}">${res.tier.toUpperCase()} risk</div>
    <div class="detail-sub" style="margin-top:4px">Top features pushing this provider toward fraud:</div>
    ${drivers}
    <div class="summary"><span class="lbl">Reviewer note</span>${rs.summary || ""}</div>
    ${verdict}
    <div class="meta-line">${meta}</div>`;
}

// ---------- score form ----------
el("score-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = el("score-btn");
  btn.disabled = true;
  btn.querySelector(".btn-label").innerHTML = '<span class="spinner"></span>';
  const fd = new FormData(e.target);
  const features = {};
  FIELDS.forEach((f) => { features[f] = Number(fd.get(f)); });
  // derive the ratio features the model also expects
  features.claims_per_patient = features.n_patients ? features.n_claims / features.n_patients : 0;
  features.reimb_per_patient = features.n_patients ? features.total_reimb / features.n_patients : 0;
  features.claims_per_physician = features.n_physicians ? features.n_claims / features.n_physicians : 0;
  el("txn-body").querySelectorAll("tr").forEach((x) => x.classList.remove("active"));
  await scoreProvider(features, null);
  btn.disabled = false;
  btn.querySelector(".btn-label").textContent = "Score";
});

init();
