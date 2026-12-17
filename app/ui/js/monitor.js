// Monitor PC (#/monitor, signed in as MON-401 or any staff): the audience screen for the three-PC demo.
// Everything on it arrives over the live feed (core.js connectLive): what the applicant PC does, what the
// banker PC does, real training progress and the measured cost of each explanation.
import { state, api, esc, icon, pct, num, ago, live, onEvents, onLive, loading, errorBox, toast } from "./core.js";

const SIDE = { application: "applicant", ticket_created: "applicant", training: "bank", ticket_updated: "bank" };
function side(e) {
  if (SIDE[e.kind]) return SIDE[e.kind];
  if (e.kind === "consult") return e.body.status ? "bank" : "applicant";
  if (e.kind === "decision") return ["loan", "apply"].includes(e.body.kind) ? "applicant" : "bank";
  return "system";
}
function describe(e) {
  const b = e.body || {};
  const who = b.applicant_id ? `<span class="mono">${esc(b.applicant_id)}</span>` : "";
  switch (e.kind) {
    case "application": return b.outcome ? `${who} applied online: <b>${esc(b.outcome)}</b> <span class="mono muted">${esc(b.ref)}</span>`
      : `${who} application ${esc(b.ref)}: <b>${esc(b.status)}</b>`;
    case "decision": return `Engine explained ${who}'s ${esc(b.kind || "loan")}: <b>${esc(b.outcome)}</b>`;
    case "ticket_created": return `${who} sent correction request <span class="mono">${esc(b.ticket_id)}</span>`;
    case "ticket_updated": return `Officer updated <span class="mono">${esc(b.ticket_id)}</span>: <b>${esc(b.status)}</b>`;
    case "consult": return b.status ? `Officer recorded consult <span class="mono">${esc(b.id)}</span>: <b>${esc(b.status)}</b>`
      : `${who} asked an officer about <b>${esc((b.program_id || "").replace(/_/g, " "))}</b>`;
    case "training": return b.phase === "started" ? `Training started by <b>${esc(b.by)}</b> (${b.epochs} epochs)`
      : b.phase === "done" ? `Training done: candidate AUC <b>${num(b.candidate.auc, 3)}</b> vs live M1 ${num(b.live_m1.auc, 3)} · not deployed`
      : `Training ${esc(b.phase)}${b.error ? ": " + esc(b.error) : ""}`;
    case "explain_metric": return `Explained (${esc(b.flow.replace("_", " "))}) in <b>${Math.round(b.ms)} ms</b>, ${b.rows.toLocaleString()} model rows`;
    default: return esc(e.kind);
  }
}

// ---------------------------------------------------------------- training panel (monitor + bank Models page)
function chart(hist) {
  if (!hist || hist.length < 2) return "";
  const W = 320, H = 90, n = hist.length;
  const line = (key, lo, hi, cls) => {
    const pts = hist.map((h, i) => `${(i / (n - 1)) * W},${H - ((h[key] - lo) / ((hi - lo) || 1)) * (H - 8) - 4}`).join(" ");
    return `<polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="2" class="${cls}"/>`;
  };
  const a = hist.map((h) => h.val_auc), l = hist.map((h) => h.val_loss);
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;color:var(--navy, #0b2a5b)" role="img" aria-label="Validation AUC and loss by epoch">
    ${line("val_auc", Math.min(...a), Math.max(...a), "")}<g style="color:#999">${line("val_loss", Math.min(...l), Math.max(...l), "")}</g></svg>
    <p class="small muted">Navy: validation AUC (higher is better) · grey: validation log-loss (lower is better), per epoch</p>`;
}
export function trainingHTML(t, canStart) {
  const run = t && !["done", "failed", "cancelled"].includes(t.phase);
  const last = t && t.history && t.history[t.history.length - 1];
  const head = `<div class="row spread wrap"><h3>${icon("layers")} Training a candidate model</h3>
    ${canStart ? (run ? `<button class="btn sm ghost" id="tcancel">Stop</button>` : `<button class="btn sm" id="tstart">${icon("refresh")} Train a candidate now</button>`) : ""}</div>`;
  if (!t) return head + `<p class="small muted">Retrains M1's exact pipeline (one-hot + scaling, MLP 12 tanh units, seed 42) on the 40,000 training rows in a separate process, one epoch at a time, and checks it on held-out rows. The candidate is never deployed: decisions keep using the M1 file whose hash is checked on every decision.${canStart ? "" : " Analysts and auditors can start a run."}</p>`;
  const prog = t.epochs ? (t.epoch || 0) / t.epochs : 0;
  return head + `<p class="small">${esc(t.job_id)} · started by ${esc(t.by_name || t.by)} ${t.started ? ago(t.started) : ""} · <b>${esc(t.phase)}</b>
      ${run && t.eta_seconds != null ? ` · about ${Math.ceil(t.eta_seconds)} s left` : ""}</p>
    <div class="progress" style="background:#e8ecf3;border-radius:6px;height:.7rem;overflow:hidden"><div style="width:${Math.round(prog * 100)}%;height:100%;background:var(--navy, #0b2a5b);transition:width .3s"></div></div>
    <p class="small muted">Epoch ${t.epoch || 0} of ${t.epochs}${t.n_train ? ` · ${t.n_train.toLocaleString()} training rows, ${t.n_val.toLocaleString()} validation rows · ${esc(t.architecture)}` : ""}</p>
    ${last ? `<table class="t small"><tr><th>Epoch</th><th>Train loss</th><th>Val loss</th><th>Val AUC</th><th>Val Brier</th></tr>
      ${t.history.slice(-4).map((h) => `<tr><td>${h.epoch}</td><td class="mono">${num(h.train_loss, 4)}</td><td class="mono">${num(h.val_loss, 4)}</td><td class="mono">${num(h.val_auc, 4)}</td><td class="mono">${num(h.val_brier, 4)}</td></tr>`).join("")}</table>` : ""}
    ${chart(t.history)}
    ${t.phase === "done" ? `<div class="note small">${icon("check")} On ${t.n_test.toLocaleString()} held-out borrowers: candidate AUC <b>${num(t.candidate.auc, 3)}</b> (Brier ${num(t.candidate.brier, 4)}) vs live M1 <b>${num(t.live_m1.auc, 3)}</b> (Brier ${num(t.live_m1.brier, 4)}).
        Not deployed: decisions still use M1 <span class="mono">${esc(t.live_m1.sha256)}</span>. Took ${num(t.seconds, 1)} s.</div>` : ""}
    ${t.phase === "failed" ? `<div class="note-red small">${esc(t.error || "failed")}</div>` : ""}`;
}
export function bindTraining(box, getState, canStart) {
  const draw = () => { box.innerHTML = trainingHTML(getState(), canStart); wire(); };
  const wire = () => {
    const s = box.querySelector("#tstart"), c = box.querySelector("#tcancel");
    if (s) s.addEventListener("click", async () => { s.disabled = true; try { await api("/api/live/train", { epochs: 40 }); } catch (e) { toast(e.message); s.disabled = false; } });
    if (c) c.addEventListener("click", async () => { c.disabled = true; try { await api("/api/live/train/cancel", {}); } catch (e) { toast(e.message); } });
  };
  draw();
  return draw;
}

// ---------------------------------------------------------------- metrics panel
const FLOW = { loan: "Loan decisions", default_risk: "Default-risk views" };
function metricsHTML(m) {
  const flows = Object.keys(m || {});
  if (!flows.length) return `<p class="small muted">No explanations yet. Apply on the applicant PC or open a case on the banker PC.</p>`;
  return `<table class="t small"><tr><th>Explanation</th><th>Runs</th><th>Time p50 / p95</th><th>Model rows p50</th><th>Reasons confirmed</th><th>Same top reason on rerun</th></tr>
    ${flows.map((f) => { const x = m[f]; return `<tr><td>${esc(FLOW[f] || f)}</td><td>${x.n}</td><td class="mono">${Math.round(x.ms_p50)} / ${Math.round(x.ms_p95)} ms</td>
      <td class="mono">${Math.round(x.rows_p50).toLocaleString()}</td><td>${x.confirmed_share == null ? "–" : pct(x.confirmed_share)}</td><td>${x.stable_share == null ? "–" : pct(x.stable_share)}</td></tr>`; }).join("")}</table>
    <p class="small muted">Measured on every real run in this session (stored events, last 500). Confirmed: the reason passed the deletion test.</p>`;
}

// ---------------------------------------------------------------- the screen
export async function monitor(el) {
  el.innerHTML = `<div class="wrap" style="max-width:1400px;margin:0 auto;padding:1rem">${loading()}</div>`;
  let st;
  try { st = await api("/api/live/state"); } catch (e) { el.innerHTML = errorBox(e); return; }
  const feed = { applicant: [], bank: [], system: [] };
  const push = (e) => { const s = side(e); feed[s].unshift(e); feed[s].length = Math.min(feed[s].length, 14); };
  st.recent.filter((e) => e.kind !== "explain_metric").forEach(push);
  let training = st.training, metrics = st.metrics, presence = st.presence;
  el.innerHTML = `<div style="max-width:1400px;margin:0 auto;padding:1rem">
    <div class="row spread wrap"><div><h1 style="margin:0">Spashta · live</h1><p class="muted" style="margin:.2rem 0">Three screens, one bank: the applicant's phone, the banker's console, and this monitor. Synthetic data.</p></div>
      <div class="row wrap" id="mhead"></div></div>
    <div class="two" style="margin-top:.8rem">
      <div class="card"><h2>${icon("user")} Applicant PC</h2><ul class="plain stack small" id="lane-applicant"></ul></div>
      <div class="card"><h2>${icon("bank")} Banker PC</h2><ul class="plain stack small" id="lane-bank"></ul></div></div>
    <div class="two">
      <div class="card" id="mtrain"></div>
      <div class="card"><h3>${icon("chart")} Explanation cost and checks</h3><div id="mmetrics"></div></div></div></div>`;
  const head = () => {
    const s = live.status, r = presence.by_role || {};
    const staff = (r.officer || 0) + (r.analyst || 0) + (r.auditor || 0);
    document.getElementById("mhead").innerHTML = `
      <span class="chip ${s === "live" ? "navy" : "warn"}">${s === "live" ? "● Live" : s === "polling" ? "Polling" : "Reconnecting…"}</span>
      <span class="chip outline">${icon("user")} ${r.applicant || 0} applicant</span>
      <span class="chip outline">${icon("bank")} ${staff} banker</span>
      <span class="chip outline">${icon("eye")} ${r.monitor || 0} monitor</span>`;
  };
  const lane = (k) => {
    document.getElementById("lane-" + k).innerHTML = feed[k].length ? feed[k].map((e) => `<li class="reason"><span class="grow">${describe(e)}</span><span class="muted mono">${ago(e.ts)}</span></li>`).join("")
      : `<li class="muted">Waiting for the ${k === "applicant" ? "applicant" : "banker"}…</li>`;
  };
  const drawTraining = bindTraining(document.getElementById("mtrain"), () => training, false);
  const drawMetrics = () => { document.getElementById("mmetrics").innerHTML = metricsHTML(metrics); };
  head(); lane("applicant"); lane("bank"); drawMetrics();
  let pending = null;
  const refreshMetrics = () => { clearTimeout(pending); pending = setTimeout(async () => { try { metrics = (await api("/api/live/state")).metrics; drawMetrics(); } catch { /* offline */ } }, 300); };
  const offE = onEvents((e) => {
    if (e.kind === "explain_metric") { refreshMetrics(); return; }
    push(e); const s = side(e); if (s !== "system") lane(s);
  });
  const offL = onLive((m) => {
    if (m.kind === "training") { training = m.body; drawTraining(); }
    else if (m.kind === "presence") { presence = m.body; head(); }
    else if (m.kind === "snapshot") { if (m.body.training) { training = m.body.training; drawTraining(); } if (m.body.metrics) { metrics = m.body.metrics; drawMetrics(); } if (m.body.presence) presence = m.body.presence; head(); }
    else if (m.kind === "status") head();
  });
  const tick = setInterval(() => { lane("applicant"); lane("bank"); }, 15000); // keep "x s ago" fresh
  return () => { offE(); offL(); clearInterval(tick); };
}
