// Bank console: B1 overview, B2 decision workbench, B3 grievance queue, B4 models, B5 report card,
// B6 bias and proxy audit, B7 fraud queue, B8 record. Staff-facing, English. Spec: docs/APP-SPEC.md §2.
import { state, t, api, inr, pct, num, esc, icon, on, toast, loading, errorBox, onEvents, onLive, live, ago, reasonText } from "./core.js";
import { bindTraining } from "./monitor.js";

const NAV = [
  ["", "Overview", "home"], ["work", "Decision workbench", "search"], ["apps", "Online applications", "file"],
  ["consults", "Program consults", "wallet"],
  ["risk", "Default risk", "alert"],
  ["tickets", "Grievance queue", "list"],
  ["record", "Record", "link"], ["report", "Report card", "chart"], ["fraud", "Fraud queue", "shield"],
  ["models", "Models", "layers"], ["audit", "Bias and proxy audit", "scale"],
];
const FEAT = (f) => (state.copy.en["feature." + f] || f);
const GROUP = (g) => (state.copy.en["group." + g] || g);

function shell(section, body) {
  return `<div class="console"><aside class="side">
    <div class="sec">Bank X · console</div>
    ${NAV.concat(state.role === "auditor" ? [["security", "Security and access", "lock"]] : []).map(([k, label, ic]) => `<a href="#/b${k ? "/" + k : ""}" class="${section === k ? "on" : ""}">${icon(ic)} ${label}${k === "tickets" ? `<span class="count hidden" id="tkcount"></span>` : ""}</a>`).join("")}
    <div class="sec">Signed in</div>
    <div class="small" style="padding:0 .7rem">${esc(state.me.bank?.name || "")}<br><span class="chip navy">${esc(state.role)}</span>
      <span class="muted mono">${esc(state.me.bank?.user_id || "")}</span></div>
  </aside><main class="main" id="bm">${body}</main></div>`;
}
function bindShell(el, rerender) {
  api("/api/grievances?status=open").then((l) => { const c = el.querySelector("#tkcount"); if (c && l.length) { c.textContent = l.length; c.classList.remove("hidden"); } }).catch(() => {});
}
const M = () => document.getElementById("bm");
const outcomeChip = (o) => o === "denied" ? `<span class="chip red">Declined</span>` : `<span class="chip navy">Approved</span>`;

// ================================================================= B1 overview
export async function overview(el) {
  const render = async () => {
    el.innerHTML = shell("", loading());
    bindShell(el, render);
    try {
      const o = await api("/api/overview");
      M().innerHTML = `
        <div class="row spread"><div><h1>Overview</h1><p class="muted">Every decision Bank X's model makes, explained and tested before anyone sees it.</p></div>
        <span class="chip warn">Synthetic data</span></div>
        <div class="kpis">
          ${kpi("Decisions explained", o.decisions)}${kpi("Declined", o.denied)}
          ${kpi("Declines with a confirmed driver", o.denied ? `${o.with_confirmed_driver}/${o.denied}` : "–")}
          ${kpi("Record errors that matter", o.error_suspects_matter)}${kpi("Open grievances", o.open_tickets)}
          ${kpi("Customer re-checks", o.rechecks)}
        </div>
        <div class="two">
          <div class="card"><div class="row spread"><h2>Recent decisions</h2><a class="btn sm ghost" href="#/b/work">${icon("search")} Explain an applicant</a></div>
            ${o.recent.length ? `<table class="t"><tr><th>Applicant</th><th>Kind</th><th>Outcome</th><th>Confirmed</th><th>Record error</th><th></th></tr>
            ${o.recent.map((r) => `<tr class="click" data-aid="${r.applicant_id}"><td>${esc(r.name)} <span class="mono muted">${r.applicant_id}</span></td><td>${r.kind}</td><td>${outcomeChip(r.outcome)}</td>
              <td>${r.confirmed}</td><td>${r.error ? `<span class="chip warn">matters</span>` : ""}</td><td class="muted small">${ago(r.created)}</td></tr>`).join("")}</table>`
            : `<p class="muted">No decisions yet. Open the workbench or the customer app to explain one.</p>`}</div>
          <div class="stack">
            <div class="card"><h2>System</h2><dl class="kv">
              <dt>Record chain</dt><dd>${o.record.intact ? `${icon("lock")} intact (${o.record.n})` : `<span style="color:var(--danger)">broken at ${o.record.first_bad}</span>`}</dd>
              <dt>Test population</dt><dd>${o.population.n ?? "–"}</dd>
              <dt>Declined by M1</dt><dd>${o.population.denied ?? "–"}</dd>
              <dt>Record disagrees with statement</dt><dd>${o.population.flagged ?? "–"}</dd></dl></div>
            <div class="card"><h2>How a decision is explained</h2><ol class="small" style="padding-left:1.1rem;margin:0">
              <li>Compare with 20 approved applicants just past the cut-off (group Shapley over 5 data sources).</li>
              <li>Test each candidate reason: swap in realistic values from similar applicants and re-score. Confirmed only if the score drop beats the bar.</li>
              <li>Cross-check the bureau record against the bank statement; re-score with the corrected entry.</li>
              <li>Write a hash-linked record that can be replayed on the same model version.</li></ol></div>
          </div></div>`;
      on(M(), "[data-aid]", "click", (e, r) => { location.hash = `#/b/work/${r.dataset.aid}`; });
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
  return onEvents(() => render());
}
const kpi = (l, v) => `<div class="kpi"><div class="l">${esc(l)}</div><div class="v">${esc(v ?? "–")}</div></div>`;

// ================================================================= B2 decision workbench
export async function workbench(el, { aid }) {
  if (aid === "new") return newApplicant(el);
  let view = state.role === "auditor" ? "auditor" : "officer";
  const render = async (fresh = false) => {
    el.innerHTML = shell("work", `
      <div class="row spread"><h1>Decision workbench</h1><span class="chip warn">Synthetic data</span></div>
      <form id="wf" class="row"><input type="text" name="aid" placeholder="Applicant ID, e.g. A40055" value="${esc(aid || "")}" aria-label="Applicant ID" style="max-width:280px">
        <button class="btn">${icon("search")} Explain</button><a class="btn ghost" href="#/b/work/new">${icon("plus")} New applicant</a>
        </form>
      <div id="wb">${aid ? loading("Running the engine: reference cohort, group Shapley, reason tests, record checks…") : `<div class="help">Enter an applicant ID, pick one from the population below, or create a new applicant. Every result is computed live by the engine.</div><div id="pop"></div>`}</div>`);
    bindShell(el, render);
    document.getElementById("wf").addEventListener("submit", (e) => { e.preventDefault(); const v = new FormData(e.target).get("aid").trim().toUpperCase(); if (v) location.hash = `#/b/work/${v}`; });
    if (!aid) return population(document.getElementById("pop"), "denied_flagged");
    const box = document.getElementById("wb");
    try {
      const role = view === "applicant" ? "applicant" : view;
      const full = await api("/api/loans/explain", { applicant_id: aid, role: view === "applicant" ? "auditor" : role, fresh });
      const app = view === "applicant" ? await api(`/api/loans/decisions/${full.decision.decision_id}?role=applicant`) : null;
      box.innerHTML = renderDecision(full, view, app);
      on(box, "[data-view]", "click", (e, b) => { view = b.dataset.view; render(); });
      const rr = document.getElementById("rerun");
      if (rr) rr.addEventListener("click", () => render(true));
      bindRecheck(box, full, () => render());
      const xg = document.getElementById("xcgo");
      if (xg) xg.addEventListener("click", async () => {
        xg.disabled = true;
        const res = document.getElementById("xcres");
        res.innerHTML = loading("Running KernelSHAP (512 coalitions), LIME (2,000 samples), the challenger and the fix check…");
        try { res.innerHTML = renderCross(full.decision, await api("/api/loans/compare", { decision_id: full.decision.decision_id, role: state.role })); }
        catch (er) { res.innerHTML = errorBox(er); }
        xg.disabled = false;
      });
    } catch (e) { box.innerHTML = errorBox(e); }
  };
  render();
}

function renderDecision(full, view, appView) {
  const d = full.decision, o = d.officer || {}, a = full.source_records.application;
  const seg = `<div class="seg" role="group" aria-label="Disclosure level">${["applicant", "officer", "auditor"].filter((v) => v !== "auditor" || state.role === "auditor").map((v) => `<button data-view="${v}" class="${view === v ? "on" : ""}">${v[0].toUpperCase() + v.slice(1)} view</button>`).join("")}</div>`;
  const head = `<div class="card"><div class="row spread wrap">
      <div class="row"><span class="disc ${d.outcome === "denied" ? "red" : ""}">${esc(full.name[0])}</span><div><h2>${esc(full.name)} <span class="mono muted">${d.applicant_id}</span></h2>
      <div class="small muted">${esc(state.copy.en["occupation." + a.occupation] || a.occupation)} · income ${inr(a.monthly_income)} · asks ${inr(a.loan_amount)} over ${a.loan_tenure_months} months</div></div></div>
      <div class="row">${outcomeChip(d.outcome)}${seg}<a class="btn sm ghost" href="#/b/programs/${d.applicant_id}">${icon("wallet")} Programs</a><a class="btn sm ghost" href="#/b/risk/${d.applicant_id}">${icon("alert")} Default risk</a><button class="btn sm ghost" id="rerun" title="Run the engine again on the live model">${icon("refresh")} Re-run live</button></div></div></div>`;
  if (view === "applicant") {
    return head + `<div class="two"><div class="card"><h3>Exactly what the customer sees</h3><p class="small muted">Ranges and shares rounded to 10%. No score, no threshold, no sensitive fields.</p>
      ${appView.reasons.map((r) => `<div class="reason ${r.status}" style="margin-top:.6rem"><span class="num">${r.rank}</span><div class="grow">${esc(reasonText(r))}<div class="small muted">about ${Math.round(r.share_rounded * 100)}% · ${r.status === "confirmed" ? "Confirmed driver" : "Not well explained"}</div></div></div>`).join("")}
      ${appView.error_suspects.filter((s) => s.matters).map((s) => `<div class="note-warn small" style="margin-top:.8rem">${esc(state.copy.en["rule." + s.rule_id])} If corrected: ${s.redecision_outcome}.</div>`).join("")}</div>
      <div class="card"><h3>Payload sent to the customer app</h3><pre class="json">${esc(JSON.stringify(appView, null, 2))}</pre></div></div>`;
  }
  const kp = `<div class="kpis">${kpi("Score (log-odds of default)", num(d.score_logodds, 3))}${kpi("Cut-off", num(d.threshold_logodds, 3))}
    ${kpi("Margin", (d.margin_logodds > 0 ? "+" : "") + num(d.margin_logodds, 3))}${kpi("P(default)", pct(d.prob_default, 1))}
    ${kpi("Model rows used", Object.values(d.rows_by_step).reduce((x, y) => x + y, 0).toLocaleString())}${kpi("Engine time", (o.seconds ?? 0) + " s")}</div>`;
  const gv = Object.entries(d.group_values);
  const maxAbs = Math.max(...gv.map(([, v]) => Math.abs(v)), 1e-9);
  const groups = `<div class="card"><h3>Influence by data source (group Shapley, log-odds)</h3><p class="small muted">Against ${esc(d.reference.name)} (${d.reference.n_medoids} weighted medoids of ${d.reference.pool_size}). Sum of positive values Σφ⁺ = ${num(d.sum_positive, 3)}.</p>
    ${gv.sort((x, y) => y[1] - x[1]).map(([g, v]) => `<div class="row" style="margin:.35rem 0"><span style="width:150px">${esc(GROUP(g))}</span>
      <div class="grow" style="position:relative;height:16px;background:var(--soft);border-radius:4px"><i style="position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--muted)"></i>
      <i style="position:absolute;top:2px;bottom:2px;${v >= 0 ? `left:50%;width:${(v / maxAbs) * 50}%;background:var(--danger)` : `right:50%;width:${(-v / maxAbs) * 50}%;background:var(--primary)`};border-radius:2px"></i></div>
      <span class="mono" style="width:70px;text-align:right">${v >= 0 ? "+" : ""}${num(v, 3)}</span></div>`).join("")}
    <p class="small muted">Red pushes toward decline, navy toward approval. Top groups split by exact Owen values: ${esc((o.top_groups || []).map(GROUP).join(", "))}.${o.rerun_agrees === false ? " <b>Top group changed on a second reference draw.</b>" : ""}</p></div>`;
  const reasons = d.reasons.length ? `<div class="card"><h3>Reasons and the Confirmed-driver test</h3>
    <table class="t"><tr><th>#</th><th>Feature</th><th>φ (Owen)</th><th>Share</th><th>Leave-one-out</th><th>Deletion Δ, 90% CI vs bar</th><th>Status</th></tr>
    ${d.reasons.map((r) => ciRow(r)).join("")}</table>
    <p class="small muted" style="margin-top:.5rem">Bar = max(τ = 10% of Σφ⁺, P90 of the other features' deletions). The red line marks the bar. ${d.sufficiency ? (d.sufficiency.still_denied ? "Sufficiency: the confirmed reasons alone still produce a decline." : "<b>Sufficiency failed:</b> many small factors.") : ""}</p></div>` : `<div class="card"><h3>Reasons</h3><p class="muted">Approved: no adverse reasons are produced.</p></div>`;
  const sens = d.sensitive_routed.length ? `<div class="card"><h3>Sensitive fields, routed for review</h3><p class="small muted">Never shown to the customer as a reason, never changed in a fix.</p>
    <table class="t"><tr><th>Field</th><th>φ</th><th>Deletion Δ</th><th>Status</th></tr>${d.sensitive_routed.map((s) => `<tr><td>${esc(FEAT(s.feature))}</td><td class="mono">${num(s.phi, 3)}</td><td class="mono">${num(s.test.delta_mean, 3)}</td>
      <td>${s.flag_for_review ? `<span class="chip warn">flag for review</span>` : `<span class="chip">not confirmed</span>`}</td></tr>`).join("")}</table></div>` : "";
  const errs = d.error_suspects.length ? `<div class="card"><h3>Record checks: bureau vs bank statement</h3>
    <table class="t"><tr><th>Rule</th><th>Account</th><th>Reported → statement</th><th>Evidence</th><th>Δ score if fixed</th><th>Matters</th><th>Re-decision</th><th></th></tr>
    ${d.error_suspects.map((s) => `<tr><td>${esc(s.rule_id)}</td><td class="mono">${esc(s.tradeline_id)}</td><td>${esc(String(s.observed))} → <b>${esc(String(s.plausible))}</b></td><td>${esc(s.evidence_status)}</td>
      <td class="mono">${num(s.delta_fix, 3)}</td><td>${s.matters ? `<span class="chip warn">${num(s.matters_score, 2)}</span>` : num(s.matters_score, 2)}</td><td>${outcomeChip(s.redecision.outcome)}</td>
      <td><button class="btn sm ghost" data-recheck-suspect="${s.suspect_id}">Re-check</button></td></tr>`).join("")}</table><div id="rcres"></div></div>`
    : `<div class="card"><h3>Record checks</h3><p class="muted">No entry on the bureau record disagrees with the bank statement.</p></div>`;
  const fix = d.fix ? `<div class="card"><h3>Tested fix</h3>${d.fix.changes.map((c) => `<div>${esc(FEAT(c.field))}: ${esc(String(c.from))} → <b>${esc(String(c.to))}</b></div>`).join("")}<p class="small muted">Outcome ${d.fix.outcome}; valid for model ${esc(d.fix.valid_for_model_version.slice(0, 12))} only.</p></div>` : "";
  const what = `<div class="card"><h3>What-if (officer re-check, logged)</h3><div class="row wrap">
      <label class="f"><span>Amount</span><input type="number" id="wa" value="${a.loan_amount}" step="5000" min="25000" max="1000000"></label>
      <label class="f"><span>Months</span><input type="number" id="wm" value="${a.loan_tenure_months}" min="6" max="60"></label>
      <label class="f"><span>Income proof</span><select id="wp">${["salary_slip", "itr", "bank_statement", "self_declared"].map((p) => `<option ${p === a.income_proof ? "selected" : ""}>${p}</option>`).join("")}</select></label>
      <button class="btn" id="wgo" style="align-self:flex-end">${icon("refresh")} Re-score</button></div><div id="wres"></div></div>`;
  let audit = "";
  if (view === "auditor") {
    const del = o.deletions || {};
    audit = `<div class="card"><h3>Auditor: all 19 on-manifold deletions</h3><p class="small muted">20 nearest reference applicants whose value differs; FOIR re-derived when income, amount or tenure change. τ = ${num(o.tau, 3)}.</p>
      <table class="t"><tr><th>Feature</th><th>Group</th><th>Δ mean</th><th>90% CI</th><th>Donors</th><th>LOO</th></tr>
      ${Object.entries(del).sort((x, y) => y[1].delta_mean - x[1].delta_mean).map(([f, v]) => `<tr><td>${esc(FEAT(f))}</td><td class="small">${esc(GROUP(Object.entries(groupsOf()).find(([, fs]) => fs.includes(f))?.[0] || ""))}</td>
        <td class="mono">${num(v.delta_mean, 3)}</td><td class="mono">[${num(v.ci90[0], 3)}, ${num(v.ci90[1], 3)}]</td><td>${v.n_donors}</td><td class="mono">${num((o.loo || {})[f], 3)}</td></tr>`).join("")}</table></div>
      <div class="two"><div class="card"><h3>Model rows by step</h3><dl class="kv">${Object.entries(d.rows_by_step).map(([k, v]) => `<dt>${k}</dt><dd>${v.toLocaleString()}</dd>`).join("")}</dl>
        <p class="small muted">Model ${esc(d.model.name)} (${esc(d.model.label)}) · sha256 ${esc(d.model.version_hash.slice(0, 16))}…<br>Record ${esc((d.record_hash || "").slice(0, 16))}…</p></div>
      <div class="card"><h3>Model inputs (exact)</h3><dl class="kv small">${Object.entries(full.model_inputs).map(([k, v]) => `<dt>${esc(FEAT(k))}</dt><dd class="mono">${esc(typeof v === "number" ? num(v, 3) : v)}</dd>`).join("")}</dl></div></div>
      <details class="card"><summary>Full decision object (contract loans/1.0)</summary><pre class="json">${esc(JSON.stringify(d, null, 2))}</pre></details>`;
  }
  const cross = `<div class="card" id="xc"><div class="row spread wrap"><div><h3>Cross-check: standard methods and a challenger model</h3>
    <p class="small muted">KernelSHAP and LIME run on the same model through the counted socket, a second model trained on the same data scores this applicant, and the suggested fix is re-scored on 5 nearby variations.</p></div>
    <button class="btn ghost" id="xcgo">${icon("scale")} Run cross-check</button></div><div id="xcres"></div></div>`;
  return head + kp + `<div class="two"><div class="stack">${reasons}${errs}${what}</div><div class="stack">${groups}${sens}${fix}</div></div>` + cross + audit;
}
// Mirrors loans/core/schema.json "groups".
const GROUPS = {
  credit_history: ["credit_vintage_months", "max_dpd_12m", "active_loans", "card_utilisation_pct", "enquiries_6m"],
  income_work: ["occupation", "monthly_income", "income_proof", "work_tenure_months"],
  bank_statement: ["avg_monthly_balance", "emi_bounces_6m", "income_regularity", "months_with_lender"],
  loan_ask: ["loan_amount", "loan_tenure_months", "foir_after_loan"],
  profile: ["age", "city_tier", "region_cluster"],
};
function groupsOf() { return GROUPS; }

function ciRow(r) {
  const [lo, hi] = r.test.ci90, bar = Math.max(r.test.tau, r.test.ref_class_p90);
  const max = Math.max(hi, bar, 0.01) * 1.15, minv = Math.min(lo, 0);
  const x = (v) => ((v - minv) / (max - minv)) * 100;
  return `<tr><td>${r.rank}</td><td>${esc(FEAT(r.feature))}<div class="small muted mono">${esc(r.code_id)}</div></td><td class="mono">${num(r.phi, 3)}</td><td>${pct(r.share_exact)}</td>
    <td>${r.test.consistency_ok ? icon("check") : icon("x")}</td>
    <td style="min-width:180px"><div class="ci"><span class="zero" style="left:${x(0)}%"></span><span class="rng" style="left:${x(lo)}%;width:${Math.max(1, x(hi) - x(lo))}%"></span><span class="barline" style="left:${x(bar)}%"></span></div>
      <div class="small mono muted">[${num(lo, 2)}, ${num(hi, 2)}] vs ${num(bar, 2)}</div></td>
    <td>${r.status === "confirmed" ? `<span class="chip navy">${icon("check")} Confirmed</span>` : `<span class="chip">Greyed</span>`}</td></tr>`;
}

function renderCross(d, c) {
  const o = d.officer || {}, dels = o.deletions || {};
  const ours = Object.fromEntries(d.reasons.map((r) => [r.feature, r]));
  const lime = Object.fromEntries(c.lime.terms.map((t) => [t.feature, t]));
  const ag = c.agreement;
  const yes = (b) => b === true ? `<span class="chip navy">${icon("check")} yes</span>` : b === false ? `<span class="chip">no</span>` : `<span class="muted">–</span>`;
  const ch = c.challenger;
  const chal = ch ? `<div class="${ch.agrees ? "note-navy" : "note-warn"}"><b>${ch.agrees ? icon("check") : icon("alert")} Challenger model: ${ch.outcome === "denied" ? "declines" : "approves"}</b>
      <span class="small">· P(default) ${pct(ch.prob_default, 1)} vs its cut-off ${pct(ch.threshold_prob, 1)}</span>
      <p class="small" style="margin:.3rem 0 0">${ch.agrees ? "A second model with the same accuracy reaches the same decision." : "A second model with the same accuracy reaches a different decision. This applicant sits where the choice of model decides the outcome: review recommended."}</p></div>`
    : `<div class="help small">Challenger model not built yet. Run <span class="mono">python -m app.compare train</span>.</div>`;
  const rows = c.shap.terms.slice(0, 10).map((t) => {
    const r = ours[t.feature], del = dels[t.feature], l = lime[t.feature];
    return `<tr><td>${esc(FEAT(t.feature))}${t.sensitive ? ` <span class="chip warn">sensitive</span>` : ""}</td>
      <td>${r ? (r.status === "confirmed" ? `<span class="chip navy">#${r.rank} confirmed</span>` : `<span class="chip">#${r.rank} greyed</span>`) : ""}</td>
      <td class="mono">${del ? num(del.delta_mean, 3) : "–"}</td>
      <td class="mono" style="color:${t.value > 0 ? "var(--danger)" : "var(--primary)"}">${t.value > 0 ? "+" : ""}${num(t.value, 3)}</td>
      <td class="mono" style="color:${l && l.value > 0 ? "var(--danger)" : "var(--primary)"}">${l ? (l.value > 0 ? "+" : "") + num(l.value * 100, 1) + " pp" : "–"}</td>
      <td class="small muted">${l ? esc(l.condition) : ""}</td></tr>`;
  }).join("");
  const passList = (xs) => xs.map((p) => `${esc(FEAT(p.feature))} ${p.passes === true ? icon("check") : p.passes === false ? icon("x") : "–"}`).join(" · ") || "–";
  const fr = c.fix_robustness;
  return `<div class="stack" style="margin-top:.8rem">${chal}
    <div class="kpis">${kpi("SHAP top reason matches ours", ag.shap_agrees_top ? "Yes" : "No")}${kpi("LIME top reason matches ours", ag.lime_agrees_top ? "Yes" : "No")}
      ${kpi("LIME local fit (R²)", num(c.lime.r2, 2))}${kpi("SHAP rows / ms", `${c.shap.rows.toLocaleString()} / ${Math.round(c.shap.ms)}`)}${kpi("LIME rows / ms", `${c.lime.rows.toLocaleString()} / ${Math.round(c.lime.ms)}`)}
      ${kpi("Fix holds on nearby variations", fr ? `${fr.passes}/${fr.trials}` : "no fix")}</div>
    <table class="t"><tr><th>Feature (by |SHAP|)</th><th>Our reason</th><th>Our deletion Δ</th><th>KernelSHAP (log-odds)</th><th>LIME (prob.)</th><th>LIME condition</th></tr>${rows}</table>
    <div class="two"><div class="help small"><b>Do their top reasons survive our test?</b><br>SHAP top 3: ${passList(ag.shap_top3_pass)}<br>LIME top 3: ${passList(ag.lime_top3_pass)}<br>
      <span class="muted">Check = its deletion CI clears the same bar our reasons must clear.</span>${ag.foir_note ? `<br><span class="muted">Our top reason is FOIR, which is computed from amount, tenure and income. SHAP and LIME credit those inputs instead, so a match on any of them counts.</span>` : ""}</div>
      <div class="help small"><b>Notes</b><br>SHAP sums to ${num(c.shap.sum, 3)} log-odds over the reference (${esc(c.shap.background)}). LIME's linear fit is off the model by ${num(c.lime.error_pp, 1)} pp at this point.
      ${fr ? `<br>Fix ${fr.fragile ? "<b>is fragile</b>" : "holds"}: ${fr.passes} of ${fr.trials} variations (${esc(fr.jitter)}) still approve.` : ""}
      ${c.screens.length ? `<br><b>Extra record screens:</b> ${c.screens.map((x) => esc(x.detail)).join("; ")}` : "<br>Extra record screens (income vs statement credits, duplicate enquiries): nothing found."}</div></div>
    <p class="small muted">Computed in ${c.seconds} s. Not shown to the customer.</p></div>`;
}

function bindRecheck(box, full, after) {
  const d = full.decision;
  const show = (el, r) => {
    el.innerHTML = r.ok ? `<div class="${r.after === "approved" ? "note-navy" : "help"}" style="margin-top:.6rem">${esc(r.before)} → <b>${esc(r.after)}</b> · score ${num(r.before_score, 3)} → ${num(r.after_score, 3)} (cut-off ${num(r.threshold, 3)}) · same model version: ${r.model_version_same ? "yes" : "no"} · record <span class="mono">${esc(r.record_hash.slice(0, 12))}…</span></div>`
      : `<div class="help" style="margin-top:.6rem">Instalment out of the supported range for this income.</div>`;
  };
  on(box, "[data-recheck-suspect]", "click", async (e, b) => {
    b.disabled = true;
    try { show(document.getElementById("rcres"), await api("/api/loans/recheck", { decision_id: d.decision_id, role: "officer", suspect_id: b.dataset.recheckSuspect })); }
    catch (er) { toast(er.message); }
    b.disabled = false;
  });
  const go = document.getElementById("wgo");
  if (go) go.addEventListener("click", async () => {
    go.disabled = true;
    try {
      show(document.getElementById("wres"), await api("/api/loans/recheck", { decision_id: d.decision_id, role: "officer",
        amount: +document.getElementById("wa").value, months: +document.getElementById("wm").value, income_proof: document.getElementById("wp").value }));
    } catch (er) { document.getElementById("wres").innerHTML = errorBox(er); }
    go.disabled = false;
  });
}

// ---------------------------------------------------------------- B2b new applicant
async function newApplicant(el) {
  const render = async (base = "A40055") => {
    el.innerHTML = shell("work", `<div class="row spread"><h1>New applicant</h1><span class="chip warn">Synthetic data</span></div>
      <div class="help">Start from an existing synthetic applicant, edit anything, and the engine explains the result live. The record is saved as a new synthetic applicant (ID N…).</div>
      <form id="bf" class="row"><input type="text" name="b" value="${esc(base)}" style="max-width:200px" aria-label="Base applicant"><button class="btn ghost">Load as template</button></form>
      <div id="nf">${loading()}</div>`);
    bindShell(el, render);
    document.getElementById("bf").addEventListener("submit", (e) => { e.preventDefault(); render(new FormData(e.target).get("b").trim().toUpperCase()); });
    try {
      const { record } = await api(`/api/applicants/${base}`);
      const ap = record.application;
      const field = (k, type, extra = "") => `<label class="f"><span>${esc(FEAT(k))}</span>${type === "select" ? extra : `<input type="number" name="${k}" value="${ap[k]}" ${extra}>`}</label>`;
      const sel = (k, opts) => `<select name="${k}">${opts.map((o) => `<option ${o === ap[k] ? "selected" : ""} value="${o}">${esc(state.copy.en["occupation." + o] || state.copy.en["values." + o] || o)}</option>`).join("")}</select>`;
      document.getElementById("nf").innerHTML = `<form id="nform" class="stack">
        <div class="card"><h3>Applicant</h3><div class="three">
          <label class="f"><span>Display name</span><input type="text" name="display_name" value="New applicant"></label>
          <label class="f"><span>Gender (not a model input)</span><select name="gender"><option ${record.gender === "F" ? "selected" : ""}>F</option><option ${record.gender === "M" ? "selected" : ""}>M</option></select></label>
          ${field("age", "n", 'min="21" max="65"')}</div></div>
        <div class="card"><h3>Application</h3><div class="three">
          ${field("loan_amount", "n", 'min="25000" max="1000000" step="5000"')}${field("loan_tenure_months", "n", 'min="6" max="60"')}${field("monthly_income", "n", 'min="8000" max="300000"')}
          ${field("occupation", "select", sel("occupation", ["salaried", "shop_based", "home_based", "gig", "msme_owner"]))}
          ${field("income_proof", "select", sel("income_proof", ["salary_slip", "itr", "bank_statement", "self_declared"]))}
          ${field("work_tenure_months", "n", 'min="0" max="480"')}</div></div>
        <div class="card"><h3>Credit record (bureau tradelines)</h3><table class="t"><tr><th>ID</th><th>Kind</th><th>Status</th><th>Outstanding</th><th>EMI</th><th>Worst late (0–4)</th><th>Late month</th></tr>
          ${record.bureau.tradelines.map((tl, i) => `<tr><td class="mono">${esc(tl.tradeline_id)}</td><td>${esc(tl.kind)}</td>
            <td><select name="tl${i}_status"><option ${tl.status === "open" ? "selected" : ""}>open</option><option ${tl.status === "closed" ? "selected" : ""}>closed</option></select></td>
            <td><input type="number" name="tl${i}_outstanding" value="${tl.outstanding}"></td><td><input type="number" name="tl${i}_emi" value="${tl.emi}"></td>
            <td><input type="number" name="tl${i}_dpd" value="${tl.dpd_bucket_12m}" min="0" max="4"></td><td><input type="text" name="tl${i}_late" value="${tl.late_month || ""}" placeholder="YYYY-MM"></td></tr>`).join("")}</table>
          <p class="small muted">Bank statement evidence is kept from the template, so changing a tradeline can create a disagreement the record checker will find.</p></div>
        <button class="btn">${icon("refresh")} Create and explain</button></form>`;
      document.getElementById("nform").addEventListener("submit", async (e) => {
        e.preventDefault();
        const f = new FormData(e.target), rec = JSON.parse(JSON.stringify(record));
        rec.display_name = f.get("display_name"); rec.gender = f.get("gender");
        for (const k of ["age", "loan_amount", "loan_tenure_months", "monthly_income", "work_tenure_months"]) rec.application[k] = Number(f.get(k));
        rec.application.occupation = f.get("occupation"); rec.application.income_proof = f.get("income_proof");
        rec.bureau.tradelines.forEach((tl, i) => {
          tl.status = f.get(`tl${i}_status`); tl.outstanding = Number(f.get(`tl${i}_outstanding`)); tl.emi = Number(f.get(`tl${i}_emi`));
          tl.dpd_bucket_12m = Number(f.get(`tl${i}_dpd`)); tl.late_month = f.get(`tl${i}_late`) || null;
        });
        delete rec.applicant_id;
        try { const r = await api("/api/applicants", { record: rec }); toast(`Created ${r.applicant_id}`); location.hash = `#/b/work/${r.applicant_id}`; }
        catch (er) { toast(er.message.slice(0, 200)); }
      });
    } catch (e) { document.getElementById("nf").innerHTML = errorBox(e); }
  };
  render();
}

// ================================================================= B3 grievance queue
export async function tickets(el, { tid }) {
  let selected = tid || null, flash = null;
  const render = async () => {
    el.innerHTML = shell("tickets", loading());
    bindShell(el, render);
    try {
      const list = await api("/api/grievances");
      if (!selected && list.length) selected = (list.find((x) => x.status !== "resolved") || list[0]).ticket_id;
      const tk = list.find((x) => x.ticket_id === selected);
      M().innerHTML = `<div class="row spread"><div><h1>Grievance queue</h1><p class="muted">Correction requests from customers, with the evidence and the re-score attached.</p></div><span class="chip warn">Synthetic data</span></div>
        <div class="two" style="grid-template-columns:minmax(0,1fr) minmax(0,1.3fr)">
          <div class="card"><table class="t"><tr><th>Ticket</th><th>Customer</th><th>Status</th><th>Opened</th></tr>
            ${list.map((x) => `<tr class="click ${x.ticket_id === flash ? "pulse" : ""}" data-tid="${x.ticket_id}" style="${x.ticket_id === selected ? "background:var(--accent)" : ""}"><td class="mono">${x.ticket_id}</td><td>${esc(x.name)}</td>
              <td>${x.status === "open" ? `<span class="chip red">open</span>` : x.status === "waiting" ? `<span class="chip warn">waiting</span>` : `<span class="chip navy">resolved</span>`}</td><td class="small muted">${ago(x.created)}</td></tr>`).join("") || `<tr><td colspan="4" class="muted">No requests yet. Send one from the customer app (correction draft screen).</td></tr>`}</table></div>
          <div>${tk ? ticketDetail(tk) : ""}</div></div>`;
      on(M(), "[data-tid]", "click", (e, r) => { selected = r.dataset.tid; render(); });
      on(M(), "[data-act]", "click", async (e, b) => {
        b.disabled = true;
        try { const r = await api(`/api/grievances/${selected}/resolve`, { action: b.dataset.act }); toast(r.resolution === "corrected" ? `Corrected. New decision: ${r.new_outcome}` : `Ticket ${r.status}`); render(); }
        catch (er) { toast(er.message); b.disabled = false; }
      });
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
  return onEvents((ev) => { if (ev.kind === "ticket_created") { flash = ev.body.ticket_id; selected = ev.body.ticket_id; toast(`New request ${ev.body.ticket_id}`); render(); } });
}
function ticketDetail(tk) {
  const p = tk.packet;
  return `<div class="card stack"><div class="row spread"><h2>${esc(tk.ticket_id)} · ${esc(tk.name)}</h2><a class="btn sm ghost" href="#/b/work/${tk.applicant_id}">Open decision</a></div>
    <dl class="kv"><dt>Applicant</dt><dd class="mono">${esc(tk.applicant_id)}</dd><dt>Account</dt><dd>${esc(p.entry.kind)} · ${esc(p.entry.tradeline_id)}</dd>
      <dt>Field</dt><dd>${esc(p.entry.field)}</dd><dt>Bureau reports</dt><dd>${esc(String(p.entry.reported))}</dd><dt>Statement shows</dt><dd>${esc(String(p.entry.evidence_value))}</dd>
      <dt>Rule</dt><dd>${esc(p.rule_id)}</dd><dt>Re-score on corrected entry</dt><dd>${esc(p.effect)}</dd><dt>Model version</dt><dd class="mono">${esc(p.model_version)}</dd></dl>
    <div class="help small"><b>Statement evidence</b><br>${p.evidence.map((e) => esc(JSON.stringify(e))).join("<br>")}</div>
    <p class="small">${esc(state.copy.en["rule." + p.rule_id] || "")}</p>
    ${tk.status !== "resolved" ? `<div class="row wrap"><button class="btn" data-act="accept">${icon("check")} Accept correction and re-decide</button>
      <button class="btn ghost" data-act="documents">Ask for documents</button><button class="btn ghost" data-act="reject">Reject</button></div>`
    : `<div class="note-navy">Resolved: ${esc(tk.resolution)}${tk.new_outcome ? ` · new decision <b>${esc(tk.new_outcome)}</b> · record <span class="mono">${esc((tk.record_hash || "").slice(0, 12))}…</span>` : ""}</div>`}
    <details><summary class="small muted">History</summary>${tk.history.map((h) => `<div class="small">${new Date(h.ts * 1000).toLocaleTimeString()} · ${esc(h.by)} · ${esc(h.status)}${h.action ? " · " + esc(h.action) : ""}</div>`).join("")}</details></div>`;
}

// ================================================================= B8 record
export async function record(el) {
  const render = async (msg = "") => {
    el.innerHTML = shell("record", loading());
    bindShell(el, render);
    try {
      const r = await api("/api/record?limit=60");
      const v = await api("/api/record/verify", {});
      M().innerHTML = `<div class="row spread"><div><h1>Record</h1><p class="muted">Append-only, hash-linked log. Each entry stores the input hash, the model version, the output and the tests.</p></div></div>
        <div class="row wrap"><div class="${v.intact ? "note-navy" : "note-red"}">${icon(v.intact ? "lock" : "alert")} <b>${v.intact ? "Chain intact" : "Chain broken at record " + v.first_bad}</b> · ${v.n} records</div>
          <button class="btn ghost" id="vf">${icon("refresh")} Verify chain</button><button class="btn ghost" id="tamper">Tamper test (on a copy)</button></div>
        ${msg}
        <div class="card"><table class="t"><tr><th>#</th><th>Time (UTC)</th><th>Flow</th><th>Applicant</th><th>Outcome</th><th>Model</th><th>Hash</th><th>Prev</th><th></th></tr>
          ${r.items.map((x) => `<tr><td>${x.seq}</td><td class="small">${esc(x.ts.replace("T", " ").replace("+00:00", ""))}</td><td>${esc(x.flow)}</td><td class="mono">${esc(x.applicant_id || "")}</td><td>${x.outcome ? outcomeChip(x.outcome) : ""}</td>
            <td class="mono small">${esc(x.model)}</td><td class="mono small">${esc(x.hash.slice(0, 10))}…</td><td class="mono small muted">${esc(x.prev_hash.slice(0, 10))}…</td>
            <td>${x.flow === "loans" ? `<button class="btn sm ghost" data-replay="${x.seq}">Replay</button>` : ""}</td></tr>`).join("")}</table></div>`;
      document.getElementById("vf").onclick = () => render();
      document.getElementById("tamper").onclick = async () => {
        const t2 = await api("/api/record/tamper-demo", {});
        render(`<div class="note-warn">Copied the log and changed one digit of record ${t2.changed_record}'s score in the copy. Verifying the copy: <b>${t2.copy_intact ? "intact" : "broken at record " + t2.first_bad}</b>. Real log: ${t2.real_log_intact ? "intact" : "broken"}.</div>`);
      };
      on(M(), "[data-replay]", "click", async (e, b) => {
        b.disabled = true;
        try { const x = await api(`/api/record/${b.dataset.replay}/replay`, {}); toast(x.matches ? `Record ${b.dataset.replay}: replay matches (score ${num(x.score_logodds, 4)})` : `Record ${b.dataset.replay}: ${x.reason || "does not match"}`); }
        catch (er) { toast(er.message); }
        b.disabled = false;
      });
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
}

// ================================================================= B5 report card
export async function report(el) {
  const render = async (refresh = false) => {
    el.innerHTML = shell("report", loading("Computing on the held-out synthetic test split (first run takes about a minute)…"));
    bindShell(el, render);
    try {
      const r = await api(`/api/report${refresh ? "?refresh=1" : ""}`);
      const det = r.detector;
      M().innerHTML = `<div class="row spread"><div><h1>Report card</h1><p class="muted">Measured on the seeded synthetic test split. Misses are shown, not hidden.</p></div>
        <button class="btn ghost" id="rf">${icon("refresh")} Recompute</button></div>
        <div class="kpis">${kpi("Declines with ≥1 confirmed driver", pct(r.confirmed_driver_rate))}${kpi("Candidate reasons confirmed", pct(r.candidates_confirmed))}
          ${kpi("Record-error precision", pct(det.precision, 1))}${kpi("Record-error recall", pct(det.recall, 1))}
          ${kpi("Model rows per decline (p50 / p95)", `${Math.round(r.rows_p50)} / ${Math.round(r.rows_p95)}`)}${kpi("Seconds per decline (p50 / p95)", `${num(r.seconds_p50, 2)} / ${num(r.seconds_p95, 2)}`)}</div>
        <div class="two"><div class="card"><h3>Record checker by planted error type</h3><table class="t"><tr><th>Error type</th><th>Found</th><th>False alarms</th><th>Missed</th></tr>
          ${Object.entries(det.by_rule).map(([k, v]) => `<tr><td>${esc(k)}</td><td>${v.tp}</td><td>${v.fp}</td><td>${v.fn}</td></tr>`).join("")}</table>
          <p class="small muted">${det.applicants} held-out applicants. Planted error labels are stored separately from the records and only used here.</p></div>
          <div class="card"><h3>Explanations</h3><dl class="kv"><dt>Declines explained</dt><dd>${r.denials_explained}</dd><dt>"Many small factors"</dt><dd>${r.many_small_factors}</dd>
            <dt>Model</dt><dd class="mono">${esc(r.model.name)} ${esc(r.model.sha256)}</dd><dt>Computed</dt><dd>${esc(r.computed)}</dd><dt>Runtime</dt><dd>${r.runtime_s} s</dd></dl>
            <p class="small muted">Reproduce: ${r.scripts.map((s) => `<span class="mono">${esc(s)}</span>`).join(" · ")}</p></div></div>`;
      const cs = await api("/api/compare/summary");
      M().insertAdjacentHTML("beforeend", benchCard(cs.bench));
      document.getElementById("rf").onclick = () => render(true);
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
}

// ================================================================= B4 models
export async function models(el) {
  let offTrain = null;
  const render = async () => {
    if (offTrain) { offTrain(); offTrain = null; }
    el.innerHTML = shell("models", loading());
    bindShell(el, render);
    try {
      const ms = await api("/api/models");
      const cs = await api("/api/compare/summary");
      M().innerHTML = `<h1>Models</h1><p class="muted">Spashta reaches every model only through a counted socket: rows in, scores out. Internals stay closed.</p>
        <div class="card" id="btrain"></div>
        <div class="three">${ms.map((m) => `<div class="card"><div class="row"><span class="disc">${icon(m.flow === "loans" ? "file" : m.flow === "offers" ? "tag" : "shield")}</span><div><h3>${esc(m.id)} · ${esc(m.label)}</h3><span class="small muted">${esc(m.flow)} · ${esc(m.adapter)}</span></div></div>
          <dl class="kv small" style="margin-top:.6rem">${m.sha256 ? `<dt>sha256</dt><dd class="mono">${esc(m.sha256.slice(0, 16))}…</dd>` : ""}${m.threshold_logodds != null ? `<dt>Cut-off (log-odds)</dt><dd>${num(m.threshold_logodds, 3)}</dd>` : ""}
          ${m.approval_rate != null ? `<dt>Approval rate (calibration)</dt><dd>${pct(m.approval_rate)}</dd>` : ""}${m.n_train ? `<dt>Training rows</dt><dd>${m.n_train.toLocaleString()}</dd>` : ""}${m.inputs ? `<dt>Inputs</dt><dd>${m.inputs}</dd>` : ""}
          ${m.connected === false ? `<dt>Status</dt><dd>not connected</dd>` : ""}</dl>${m.note ? `<p class="small muted">${esc(m.note)}</p>` : ""}</div>`).join("")}</div>${modelCompare(cs.challenger)}`;
      let tr = (live.snapshot && live.snapshot.training) || null;
      if (!tr) { try { tr = (await api("/api/live/state")).training; } catch { /* officer: no access needed to view */ } }
      const draw = bindTraining(document.getElementById("btrain"), () => tr, ["analyst", "auditor"].includes(state.role));
      offTrain = onLive((m) => { if (m.kind === "training" || (m.kind === "snapshot" && m.body.training)) { tr = m.kind === "training" ? m.body : m.body.training; draw(); } });
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
  return () => { if (offTrain) offTrain(); };
}

// ================================================================= B6 bias and proxy audit
export async function audit(el) {
  const render = async () => {
    el.innerHTML = shell("audit", loading("Running the offers steering check across the population…"));
    bindShell(el, render);
    try {
      const a = await api("/api/offers/audit?limit=400");
      const o = await api("/api/overview");
      M().innerHTML = `<h1>Bias and proxy audit</h1><p class="muted">Screens for human review. They flag where a model or ranking departs from what was disclosed; they do not prove discrimination.</p>
        <div class="kpis">${kpi("Applicants checked (offers)", a.applicants)}${kpi("Order departs from lowest cost", a.steering_flagged)}${kpi("Top offer changes with occupation only", a.top_changed_by_occupation)}${kpi("Median extra cost when flagged", inr(a.median_extra_cost_inr))}</div>
        <div class="two"><div class="card"><h3>Offers: steering check</h3><p class="small">The platform's ranker (fixture R3) is compared with the disclosed metric, total cost of credit. For each applicant, occupation alone is flipped and the offers re-ranked.</p></div>
        <div class="card"><h3>Loans: sensitive fields</h3><p class="small">Occupation, age, city tier and area are never customer reasons. When the deletion test confirms one moved a decision, it is routed to the officer for review (see the workbench, auditor view).</p><p class="small muted">Decisions explained this session: ${o.decisions}.</p></div></div>`;
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
}

// ================================================================= B7 fraud queue
export async function fraud(el) {
  const render = async () => {
    el.innerHTML = shell("fraud", loading());
    bindShell(el, render);
    try {
      const q = await api("/api/fraud/queue");
      M().innerHTML = `<h1>Fraud queue</h1><p class="muted">Held payments with the full, tested reasons, compared with each customer's own last 30 days.</p>
        <div class="card"><table class="t"><tr><th>Payment</th><th>Customer</th><th>Amount</th><th>Score</th><th>Reasons (analyst)</th><th>Customer will see</th></tr>
        ${q.items.map((x) => `<tr><td class="mono">${esc(x.txn_id)}</td><td class="mono">${esc(x.customer_id)}</td><td>${inr(x.amount)}</td><td class="mono">${num(x.score, 3)}</td>
          <td class="small">${(x.reasons || []).map((r) => `${esc(r.group)}: ${esc(r.text_en || r.text)} ${r.status ? `<span class="chip ${r.status === "confirmed" ? "navy" : ""}">${esc(r.status)}</span>` : ""}`).join("<br>")}</td>
          <td class="small">${(x.customer_reasons || []).map((r) => esc(r.text_en || r.text)).join("<br>")}</td></tr>`).join("")}</table></div>`;
    } catch (e) {
      M().innerHTML = `<h1>Fraud queue</h1><div class="help">${e.status === 503 ? "The fraud engine is not connected yet. When <span class='mono'>fraud/xai/api.py</span> exists with <span class='mono'>handle(method, path, body)</span>, this screen and the customer's held-payment screen switch on automatically (see app/README.md)." : esc(e.message)}</div>`;
    }
  };
  render();
}

// ---------------------------------------------------------------- comparison panels (from the shap branch)
function modelCompare(c) {
  if (!c) return `<div class="help" style="margin-top:1rem">Challenger comparison not built yet. Run <span class="mono">python -m app.compare train</span> (about 40 s).</div>`;
  const m = c.models, a = c.agreement, n = c.n_test;
  const row = (id, label, x) => `<tr><td><b>${id}</b> ${esc(label)}</td><td class="mono">${num(x.auc, 4)}</td><td>${pct(x.approval, 1)}</td><td class="mono">${num(x.batch_100_ms_p50, 2)}</td></tr>`;
  const dis = a.m1_declines_m2_approves + a.m1_approves_m2_declines;
  return `<div class="card" style="margin-top:1rem"><h2>Same data, different models</h2>
    <p class="small muted">All three trained on the same ${c.n_train.toLocaleString()} synthetic applicants, cut-offs set to approve about 55% on the calibration split, measured on ${n.toLocaleString()} held-out applicants.</p>
    <div class="two"><table class="t"><tr><th>Model</th><th>AUC</th><th>Approves</th><th>ms per 100</th></tr>
      ${row("M1", "Bank X, MLP(12) · live", m.M1)}${row("M2", "stack: XGBoost + LightGBM + MLP", m.M2)}${row("LR", "logistic regression baseline", m.logistic)}</table>
    <div class="note-warn"><b>${icon("alert")} ${dis.toLocaleString()} of ${n.toLocaleString()} applicants (${pct(dis / n, 1)}) get a different decision from M2 than from M1</b>
      <p class="small" style="margin:.4rem 0 0">${a.m1_declines_m2_approves.toLocaleString()} declined by M1 would be approved by M2; ${a.m1_approves_m2_declines.toLocaleString()} the other way. The models are equally accurate, so for these applicants the outcome depends on which model the bank happens to deploy. The workbench's cross-check shows this per applicant.</p></div></div>
    <p class="small muted">Recipe from the <span class="mono">shap</span> branch, retrained here: ${esc(c.recipe)}. sha256 ${esc(c.sha256.slice(0, 12))}…, fit in ${c.fit_seconds} s. M2 is for comparison only and never decides.</p></div>`;
}

function benchCard(b) {
  if (!b) return `<div class="help" style="margin-top:1rem">Explanation benchmark not run yet. Run <span class="mono">python -m app.compare bench --n 30</span>.</div>`;
  const o = b.methods.ours, sh = b.methods.shap, li = b.methods.lime;
  const r = (x) => x == null ? "–" : pct(x);
  return `<div class="card" style="margin-top:1rem"><h2>Our method vs KernelSHAP and LIME</h2>
    <p class="small muted">${b.n} declines from the held-out split, each explained by all three methods on the same model; SHAP and LIME re-run ${b.reruns} times with different seeds. Computed ${esc(b.computed)}.</p>
    <table class="t"><tr><th>Measure</th><th>Ours (group Shapley + deletion test)</th><th>KernelSHAP</th><th>LIME</th></tr>
      <tr><td>Same top reason on every rerun</td><td class="small">deterministic (fixed seeds)</td><td>${r(sh.stable_top)}</td><td>${r(li.stable_top)}</td></tr>
      <tr><td>Same top 3 on every rerun</td><td class="small">deterministic (fixed seeds)</td><td>${r(sh.stable_top3)}</td><td>${r(li.stable_top3)}</td></tr>
      <tr><td>Top reason matches ours</td><td>–</td><td>${r(sh.agrees_with_our_top)}</td><td>${r(li.agrees_with_our_top)}</td></tr>
      <tr><td>Top reason passes our deletion test</td><td>${r(o.with_confirmed)} have ≥1 confirmed</td><td>${r(sh.top_passes_our_test)}</td><td>${r(li.top_passes_our_test)}</td></tr>
      <tr><td>Model rows per decision (p50)</td><td>${Math.round(o.rows_p50).toLocaleString()}</td><td>${Math.round(sh.rows_p50).toLocaleString()}</td><td>${Math.round(li.rows_p50).toLocaleString()}</td></tr>
      <tr><td>Seconds per decision (p50)</td><td>${num(o.seconds_p50, 2)}</td><td>${num(sh.seconds_p50, 2)}</td><td>${num(li.seconds_p50, 2)}</td></tr>
      ${li.r2_p50 != null ? `<tr><td>LIME local fit R² (p50)</td><td>–</td><td>–</td><td>${num(li.r2_p50, 2)}</td></tr>` : ""}</table>
    <p class="small muted">${esc(b.note)} Our method's rows include the reason test and the record checks; SHAP and LIME give attributions only, with no test. Reproduce: <span class="mono">python -m app.compare bench --n ${b.n}</span>.</p></div>`;
}

// ================================================================= population picker (moved from the customer side)
async function population(box, filter) {
  const filters = [["denied_flagged", "Declined, record disagrees"], ["denied", "Declined"], ["approved", "Approved"], ["custom", "Created here"], ["all", "All"]];
  box.innerHTML = loading();
  try {
    const d = await api(`/api/applicants?filter=${filter}&limit=25`);
    box.innerHTML = `<div class="card"><div class="row wrap">${filters.map(([f, l]) => `<button class="chip ${f === filter ? "navy" : ""}" data-pf="${f}">${l}</button>`).join("")}
      <span class="small muted">${d.total} applicants</span></div>
      <table class="t"><tr><th>Applicant</th><th>Occupation</th><th>Asks</th><th>Outcome</th></tr>
      ${d.items.map((a) => `<tr class="click" data-aid="${a.applicant_id}"><td>${esc(a.name)} <span class="mono muted">${a.applicant_id}</span></td>
        <td>${esc(state.copy.en["occupation." + a.occupation] || a.occupation || "")}</td><td>${inr(a.amount)} · ${a.months} mo</td>
        <td>${a.denied === true ? outcomeChip("denied") : a.denied === false ? outcomeChip("approved") : ""}</td></tr>`).join("")}</table></div>`;
    on(box, "[data-pf]", "click", (e, b) => population(box, b.dataset.pf));
    on(box, "[data-aid]", "click", (e, r) => { location.hash = `#/b/work/${r.dataset.aid}`; });
  } catch (e) { box.innerHTML = errorBox(e); }
}

// ================================================================= B9 online applications
const CONSENT_LABEL = { bureau: "Credit record", statement: "Statement", processing: "Processing", updates: "Updates" };
export async function applications(el) {
  const render = async () => {
    el.innerHTML = shell("apps", loading());
    bindShell(el, render);
    try {
      const list = await api("/api/applications");
      M().innerHTML = `<div class="row spread"><div><h1>Online applications</h1>
        <p class="muted">Applications customers signed in the app with a one-time code. Each was decided live by the engine; consents are stored with time and wording version.</p></div>
        <span class="chip warn">Synthetic data</span></div>
        <div class="card">${list.length ? `<table class="t"><tr><th>Reference</th><th>Applicant</th><th>Asks</th><th>Purpose</th><th>Consents</th><th>Outcome</th><th>Status</th><th></th></tr>
        ${list.map((a) => `<tr class="click" data-aid="${a.applicant_id}"><td class="mono">${esc(a.ref)}</td><td class="mono">${esc(a.applicant_id)}</td>
          <td>${inr(a.amount)} · ${a.months} mo</td><td>${esc(a.purpose.replace("_", " "))}</td>
          <td>${Object.entries(a.consents).map(([k, v]) => `<span class="chip ${v ? "outline" : "red"}" title="${v ? "given" : "not given or withdrawn"}">${v ? icon("check") : icon("x")} ${CONSENT_LABEL[k] || k}</span>`).join(" ")}</td>
          <td>${a.outcome ? outcomeChip(a.outcome) : ""}</td><td>${esc(a.status)}</td><td class="muted small">${ago(a.created)}</td></tr>`).join("")}</table>`
        : `<p class="muted">No online applications yet. Sign in to the customer app and choose "Apply for a personal loan".</p>`}</div>`;
      on(M(), "[data-aid]", "click", (e, r) => { location.hash = `#/b/work/${r.dataset.aid}`; });
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
  return onEvents((ev) => { if (ev.kind === "application") render(); });
}

// ================================================================= B10 security and access (auditor)
export async function security(el) {
  const render = async () => {
    el.innerHTML = shell("security", loading());
    bindShell(el, render);
    try {
      const s = await api("/api/security/overview");
      const st = s.settings;
      M().innerHTML = `<div class="row spread"><div><h1>Security and access</h1>
        <p class="muted">Who looked at what, who is signed in, and whether the bank's model is the one it was trained as.</p></div>
        <span class="chip warn">Synthetic data</span></div>
        <div class="kpis">
          ${kpi("Model file matches manifest", s.model_integrity.ok ? "Yes" : "No")}
          ${kpi("Active sessions", s.sessions.length)}
          ${kpi("Sign-in", "Password + one-time code")}
          ${kpi("Code expiry", `${st.otp_seconds / 60} min, ${st.otp_tries} tries`)}
          ${kpi("Lock after", `${st.lock_after} failures, ${st.lock_minutes} min`)}
          ${kpi("Idle sign-out", `customer ${st.idle_minutes.customer} min, staff ${st.idle_minutes.bank} min`)}
        </div>
        ${st.demo_codes_on_screen ? `<div class="note small">Demo mode: one-time codes are shown on screen as a simulated text message. Set SPASHTA_DEMO=0 to turn this off.</div>` : ""}
        <div class="two">
          <div class="card"><h2>Access log</h2><p class="small muted">Every staff view of a decision, model inputs, application or ticket action.</p>
            <table class="t"><tr><th>When</th><th>Who</th><th>Role</th><th>Action</th><th>Target</th></tr>
            ${s.access_log.map((r) => `<tr><td class="small muted">${ago(r.ts)}</td><td class="mono">${esc(r.user_id)}</td><td>${esc(r.role)}</td><td>${esc(r.action.replaceAll("_", " "))}</td><td class="mono small">${esc(r.target)}</td></tr>`).join("")}</table></div>
          <div class="stack">
            <div class="card"><h2>Signed in now</h2><table class="t"><tr><th>App</th><th>User</th><th>Role</th><th>Last active</th></tr>
              ${s.sessions.map((x) => `<tr><td>${x.app}</td><td class="mono">${esc(x.user_id)}</td><td>${esc(x.role)}</td><td class="small muted">${ago(x.last_seen)}</td></tr>`).join("")}</table></div>
            <div class="card"><h2>Model integrity</h2><dl class="kv"><dt>Expected (manifest)</dt><dd class="mono">${esc(s.model_integrity.expected || "–")}</dd>
              <dt>Actual (file)</dt><dd class="mono">${esc(s.model_integrity.actual || "–")}</dd></dl>
              <p class="small muted">If these differ, the server refuses to make decisions until the model is restored.</p></div>
          </div></div>`;
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
}

// ================================================================= B11 program consults and the programs panel
const PROG = { rd_saver: "Monthly saver (recurring deposit)", fd: "Fixed deposit", credit_builder_card: "Credit-builder card",
  personal: "Personal loan", gold: "Gold loan", consolidation: "Loan consolidation" };
const SIG = { regular_income: "Regular income", monthly_surplus: "Monthly surplus after instalments", thin_buffer: "Small savings cushion",
  idle_balance: "Idle balance", low_debt: "Low instalment share", long_relationship: "Long relationship", thin_file: "Short credit history",
  past_late_payment: "Late payment in 12 months", can_pledge: "Balance to back a card", clean_repayment: "No late payments or bounces",
  room_for_emi: "Room for another instalment", few_enquiries: "Few recent enquiries", needs_quick_credit: "Recent credit searches",
  many_loans: "Several open loans", high_card_use: "High card use", heavy_emi: "Heavy instalments" };
const RULE = { min_income: "income below ₹5,000", min_balance: "balance too low", no_recent_default: "serious late payment in 12 months",
  has_loans: "fewer than 2 open loans", emi_guard: "instalments already take half the income: do not pitch new credit" };

function programPanel(r, focus) {
  const items = [...r.items].sort((a, b) => (a.rank || 9) - (b.rank || 9) || b.fit - a.fit);
  const card = (it) => `<div class="card ${it.id === focus ? "note-navy" : ""}">
    <div class="row spread wrap"><h3>${esc(PROG[it.id])} ${it.rank ? `<span class="chip navy">#${it.rank} for this customer</span>` : `<span class="chip">not suggested</span>`}</h3>
      <span class="small muted">fit ${pct(it.fit)} · ${esc(it.kind)}</span></div>
    ${it.do_not_pitch ? `<div class="note-red small">${icon("alert")} Do not pitch: ${esc(RULE.emi_guard)}</div>` : ""}
    ${!it.eligible ? `<p class="small muted">Not eligible: ${it.failed_rules.map((x) => esc(RULE[x] || x)).join("; ")}</p>`
      : !it.rank ? `<p class="small muted">${it.fit === 0 ? `None of its core signals (${it.core.map((c) => esc(SIG[c])).join(", ")}) applies to this customer.` : "Eligible, but three other programs fit better."}</p>` : ""}
    <table class="t small"><tr><th>Signal</th><th>Customer's value</th><th>Weight</th><th>Strength</th><th>Share</th><th>Test</th></tr>
      ${it.signals.map((sg) => `<tr><td>${esc(SIG[sg.id])}${it.core.includes(sg.id) ? ` <span class="chip outline">core</span>` : ""}</td><td class="mono">${esc(sg.value)} ${esc(sg.unit)}</td>
        <td>${sg.weight}</td><td>${num(sg.strength, 2)}</td><td>${pct(sg.share)}</td>
        <td>${sg.confirmed ? `<span class="chip navy">${icon("check")} confirmed</span>` : sg.contribution > 0 ? `<span class="chip">minor</span>` : ""}</td></tr>`).join("")}</table>
    ${it.rank ? `<div class="two" style="margin-top:.6rem"><div><b class="small">Talking points (customer's own numbers)</b>
        ${it.talking_points.map((tp) => `<p class="talk small">${esc(tp.text)}${tp.confirmed ? "" : ` <span class="muted">(minor)</span>`}</p>`).join("")}</div>
      <div><b class="small">Must disclose</b><ul class="small">${it.disclose.map((d) => `<li>${esc(d)}</li>`).join("")}</ul></div></div>` : ""}
  </div>`;
  return `<div class="card soft small"><b>How this is ranked.</b> ${esc(r.method.score)}. ${esc(r.method.test)}. ${esc(r.method.guard)}.
      Never used: ${r.method.never_used.join(", ")}.</div>
    <div class="stack">${items.map(card).join("")}</div>`;
}

export async function programsFor(el, { aid }) {
  const render = async () => {
    el.innerHTML = shell("consults", loading());
    bindShell(el, render);
    try {
      const r = await api(`/api/programs/${aid}`);
      M().innerHTML = `<div class="row spread"><div><h1>Programs for ${esc(r.name)} <span class="mono muted">${esc(aid)}</span></h1>
        <p class="muted">Why each program was or wasn't suggested to this customer.</p></div><a class="btn sm ghost" href="#/b/work/${aid}">Open the loan decision</a></div>
        ${programPanel(r, null)}`;
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
}

export async function consults(el, { cid }) {
  let selected = cid || null;
  const render = async () => {
    el.innerHTML = shell("consults", loading());
    bindShell(el, render);
    try {
      const list = await api("/api/consults");
      if (!selected && list.length) selected = list[0].id;
      const c = list.find((x) => x.id === selected);
      M().innerHTML = `<div class="row spread"><div><h1>Program consults</h1>
        <p class="muted">Customers who asked to talk about a suggested program. Use the reasons and talking points to explain it, and the disclosures before they decide.</p></div>
        <span class="chip warn">Synthetic data</span></div>
        <div class="two" style="grid-template-columns:minmax(220px,1fr) 3fr">
          <div class="card">${list.length ? `<table class="t"><tr><th>Request</th><th>Program</th><th>Status</th></tr>
            ${list.map((x) => `<tr class="click ${x.id === selected ? "on" : ""}" data-cid="${x.id}"><td class="mono">${x.id}<br><span class="muted">${esc(x.applicant_id)} · ${ago(x.created)}</span></td>
              <td>${esc(PROG[x.program_id])}</td><td>${x.status === "open" ? `<span class="chip outline">open</span>` : `<span class="chip">${esc(x.outcome || x.status)}</span>`}</td></tr>`).join("")}</table>`
            : `<p class="muted">No requests yet. In the customer app, open "Programs for you" and ask an officer.</p>`}</div>
          <div id="cdet">${c ? loading() : ""}</div></div>`;
      on(M(), "[data-cid]", "click", (e, r) => { selected = r.dataset.cid; render(); });
      if (!c) return;
      const r = await api(`/api/programs/${c.applicant_id}`);
      const officer = state.role === "officer";
      document.getElementById("cdet").innerHTML = `<div class="card"><div class="row spread wrap"><h2>${esc(r.name)} <span class="mono muted">${esc(c.applicant_id)}</span> asks about ${esc(PROG[c.program_id])}</h2>
          <a class="btn sm ghost" href="#/b/work/${c.applicant_id}">Loan decision</a></div>
          ${c.history.length > 1 ? `<p class="small muted">${c.history.slice(1).map((h) => `${esc(h.by)}: ${esc(h.outcome)}${h.note ? " (" + esc(h.note) + ")" : ""}`).join(" · ")}</p>` : ""}
          ${c.status === "open" && officer ? `<form id="cres" class="row wrap"><input type="text" name="note" maxlength="500" placeholder="Note (optional)" style="max-width:320px">
            <button class="btn sm" name="o" value="enrolled">Enrolled</button><button class="btn sm ghost" name="o" value="follow_up">Follow up</button>
            <button class="btn sm ghost" name="o" value="not_interested">Not interested</button></form>`
            : c.status === "open" ? `<p class="small muted">Only officers record the outcome.</p>` : ""}</div>
        ${programPanel(r, c.program_id)}`;
      const f = document.getElementById("cres");
      if (f) f.addEventListener("submit", async (e) => {
        e.preventDefault();
        try { await api(`/api/consults/${c.id}/resolve`, { outcome: e.submitter.value, note: new FormData(f).get("note") || "" }); toast(`Recorded: ${e.submitter.value.replace("_", " ")}`); render(); }
        catch (x) { toast(x.message); }
      });
    } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
  return onEvents((ev) => { if (ev.kind === "consult") { if (!selected) selected = ev.body.id; render(); } });
}

// ================================================================= B12 default risk, explained
const BAND = { low: ["Low", ""], watch: ["Watch", "outline"], high: ["High", "warn"] };
const riskVal = (f, v) => v == null ? "–" : typeof v !== "number" ? v
  : ["foir_after_loan", "income_regularity"].includes(f) ? pct(v) : Number.isInteger(v) ? v.toLocaleString("en-IN") : num(v, 2);
const bandChip = (b) => `<span class="chip ${BAND[b][1]}">${BAND[b][0]}</span>`;

export async function risk(el, { aid }) {
  let tab = "high", offset = 0;
  const overview = async () => {
    const o = await api("/api/risk/overview");
    const q = o.quality, m = o.method;
    const max = Math.max(...q.deciles.map((d) => Math.max(d.predicted, d.actual)));
    const bar = (v, cls) => `<span class="bar ${cls}" style="display:inline-block;height:.55rem;width:${(v / max) * 100}%"></span>`;
    M().innerHTML = `<div class="row spread"><div><h1>Default risk</h1>
        <p class="muted">M1's predicted chance that a borrower defaults, explained against low-risk repayers and checked against what actually happened in the held-out test data.</p></div>
        <span class="chip warn">Synthetic data</span></div>
      <div class="note small">${icon("shield")} For supporting borrowers early (reminders, tenure, counselling). Nothing here approves, declines or calls in a loan on its own. Age, occupation, city tier and region are never a reason.</div>
      <div class="two">
        <div class="card"><h3>Does the model rank risk well?</h3>
          <p class="small muted">${q.n.toLocaleString()} held-out borrowers with known outcomes · ${pct(q.default_rate, 1)} defaulted</p>
          <table class="t small"><tr><th>Measure</th><th>Value</th><th>Reads as</th></tr>
            <tr><td>AUC</td><td class="mono">${num(q.auc, 3)}</td><td>chance a defaulter is ranked above a repayer</td></tr>
            <tr><td>Brier score</td><td class="mono">${num(q.brier, 4)}</td><td>average squared error of the probability (lower is better)</td></tr></table>
          <h3 style="margin-top:.8rem">Bands</h3>
          <table class="t small"><tr><th>Band</th><th>Rule</th><th>Borrowers</th><th>Predicted</th><th>Actually defaulted</th></tr>
            ${["low", "watch", "high"].map((b) => `<tr><td>${bandChip(b)}</td><td>${esc(m.bands[b])}</td><td>${q.bands[b].n.toLocaleString()}</td>
              <td>${pct(q.bands[b].predicted, 1)}</td><td><b>${pct(q.bands[b].actual, 1)}</b> <span class="muted">(${q.bands[b].defaults})</span></td></tr>`).join("")}</table></div>
        <div class="card"><h3>Calibration by decile</h3><p class="small muted">Predicted (navy) vs actual default rate (grey), lowest-risk tenth first.</p>
          <table class="t small">${q.deciles.map((d) => `<tr><td>${d.decile}</td><td style="width:60%">${bar(d.predicted, "")}<br>${bar(d.actual, "muted")}</td>
            <td class="mono">${pct(d.predicted, 1)} / ${pct(d.actual, 1)}</td></tr>`).join("")}</table></div></div>
      <div class="card"><div class="row spread wrap"><h3>Are the explanations reliable?</h3><button class="btn sm ghost" id="val">${icon("refresh")} Run the check</button></div>
        <div id="valout" class="small">${o.validation ? valText(o.validation) : `<span class="muted">On a fixed sample of 60 Watch/High borrowers: is the top reason confirmed by the swap test, and is it the same against a second draw of low-risk repayers? Takes about 5 seconds.</span>`}</div></div>
      <div class="card"><div class="row spread wrap"><h3>Borrowers by risk</h3><div class="seg" id="bt">${["high", "watch", "low"].map((b) => `<button class="${b === tab ? "on" : ""}" data-b="${b}">${BAND[b][0]}</button>`).join("")}</div></div>
        <div id="book">${loading()}</div></div>
      <details class="card soft small"><summary>Method</summary><p>Model ${esc(m.model)} <span class="mono">${esc(m.version_hash.slice(0, 12))}</span>.
        Why: exact group Shapley of the log-odds against ${esc(m.reference.name)} (${m.reference.n_medoids} weighted medoids of ${m.reference.pool_size}), then exact Owen values inside the top group.
        Test: swap one group for the low-risk repayers' values; it is a confirmed driver if the log-odds drop by at least ${esc(m.tau)}. Never reasons: ${m.never_reasons.join(", ")}.</p></details>`;
    on(M(), "#val", "click", async (e, b) => { b.disabled = true; document.getElementById("valout").innerHTML = loading();
      try { document.getElementById("valout").innerHTML = valText(await api("/api/risk/validate")); } catch (x) { toast(x.message); } b.disabled = false; });
    on(M(), "#bt [data-b]", "click", (e, b) => { tab = b.dataset.b; offset = 0; M().querySelectorAll("#bt button").forEach((x) => x.classList.toggle("on", x === b)); loadBook(); });
    loadBook();
  };
  const valText = (v) => `On ${v.n} Watch/High borrowers: top reason confirmed by the swap test in <b>${pct(v.top_confirmed)}</b>;
    same top reason against a second reference draw in <b>${pct(v.top_stable)}</b>. ${Math.round(v.rows_p50).toLocaleString()} model rows and ${Math.round(v.ms_p50)} ms per explanation (p50; p95 ${Math.round(v.ms_p95)} ms).`;
  const loadBook = async () => {
    const box = document.getElementById("book");
    try {
      const r = await api(`/api/risk/book?band=${tab}&limit=20&offset=${offset}`);
      box.innerHTML = `<table class="t small"><tr><th>Borrower</th><th>Predicted default</th><th>Band</th></tr>
        ${r.items.map((i) => `<tr class="click" data-aid="${i.applicant_id}"><td>${esc(i.name)} <span class="mono muted">${i.applicant_id}</span></td><td class="mono">${pct(i.pd, 1)}</td><td>${bandChip(i.band)}</td></tr>`).join("")}</table>
        <div class="row spread small"><span class="muted">${offset + 1}–${Math.min(offset + 20, r.total)} of ${r.total.toLocaleString()}</span>
          <span>${offset > 0 ? `<button class="btn sm ghost" data-pg="-20">Previous</button>` : ""}${offset + 20 < r.total ? `<button class="btn sm ghost" data-pg="20">Next</button>` : ""}</span></div>`;
      on(box, "[data-aid]", "click", (e, r) => { location.hash = `#/b/risk/${r.dataset.aid}`; });
      on(box, "[data-pg]", "click", (e, b) => { offset += Number(b.dataset.pg); loadBook(); });
    } catch (e) { box.innerHTML = errorBox(e); }
  };
  const one = async () => {
    const r = await api(`/api/risk/${aid}`);
    const confirmed = r.groups.filter((g) => !g.hidden && g.confirmed);
    M().innerHTML = `<div class="row spread wrap"><div><a class="small" href="#/b/risk">${icon("back")} Default risk</a>
        <h1>${esc(r.name)} <span class="mono muted">${esc(aid)}</span></h1></div>
        <div class="row"><a class="btn sm ghost" href="#/b/work/${aid}">Loan decision</a><a class="btn sm ghost" href="#/b/programs/${aid}">Programs</a></div></div>
      ${r.record_flags ? `<div class="note-red small">${icon("alert")} The credit record has ${r.record_flags} suspected error(s). The risk below may be overstated: check the loan decision's record check before acting.</div>` : ""}
      <div class="two">
        <div class="card"><p class="small muted">Predicted chance of default</p><p style="font-size:2rem;margin:.2rem 0"><b>${pct(r.pd, 1)}</b> ${bandChip(r.band)}</p>
          <p class="small">Low-risk repayers average <b>${pct(r.reference_pd, 1)}</b>. The gap is ${num(r.score_logodds - r.reference_logodds, 2)} in log-odds, split below.</p></div>
        <div class="card"><h3>What the officer can offer</h3>
          ${r.actions.length ? `<ul class="small">${r.actions.map((a) => `<li>${esc(a.text)} <span class="muted">(${esc(FEAT(a.feature))})</span></li>`).join("")}</ul>` : `<p class="small muted">No actionable driver. The risk comes from history or facts the borrower can't change now.</p>`}
          <p class="small muted">Support only: a reminder, a tenure talk, counselling. Any change to the loan goes through normal review.</p></div></div>
      ${r.review_flag ? `<div class="note-red small">${icon("scale")} Auditor flag: the sensitive profile group is a confirmed driver of this borrower's risk. Review for proxy effects; it is never shown as a reason.</div>` : ""}
      <div class="card"><h3>Why this risk: against low-risk repayers</h3>
        <table class="t small"><tr><th>Group</th><th>Adds (log-odds)</th><th>Share</th><th>Swap test: risk if this group matched low-risk repayers</th><th>Test</th></tr>
          ${r.groups.map((g) => g.hidden ? `<tr><td>${esc(GROUP(g.group))}</td><td colspan="4" class="muted">Sensitive: never a reason. Auditors see the value.</td></tr>`
            : `<tr><td>${esc(GROUP(g.group))}${g.sensitive ? ` <span class="chip outline">sensitive</span>` : ""}</td><td class="mono">${g.value >= 0 ? "+" : ""}${num(g.value, 2)}</td><td>${g.value > 0 ? pct(g.share) : ""}</td>
              <td>${pct(g.pd_after, 1)} ${bandChip(g.band_after)}</td><td>${g.confirmed ? `<span class="chip navy">${icon("check")} confirmed</span>` : g.value > 0 ? `<span class="chip">minor</span>` : ""}</td></tr>`).join("")}</table>
        <p class="small muted">Confirmed: swapping the group lowers the log-odds by at least ${num(r.tau, 2)} (10% of the positive contributions). ${confirmed.length} of ${r.groups.length} groups confirmed. ${r.rows.toLocaleString()} model rows, ${r.ms} ms.</p></div>
      ${r.top_group ? `<div class="card"><h3>Inside ${esc(GROUP(r.top_group))}</h3><table class="t small"><tr><th>Field</th><th>Borrower's value</th><th>Adds (log-odds)</th><th>Share of total</th></tr>
        ${r.features.map((f) => `<tr><td>${esc(FEAT(f.feature))}</td><td class="mono">${esc(riskVal(f.feature, r.model_inputs[f.feature]))}</td>
          <td class="mono">${f.value >= 0 ? "+" : ""}${num(f.value, 2)}</td><td>${f.value > 0 ? pct(f.share) : ""}</td></tr>`).join("")}</table></div>` : ""}`;
  };
  const render = async () => {
    el.innerHTML = shell("risk", loading());
    bindShell(el, render);
    try { await (aid ? one() : overview()); } catch (e) { M().innerHTML = errorBox(e); }
  };
  render();
}
