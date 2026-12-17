// Customer app (phone column): picker, C1 home, C2 loan decision,
// C4 what can I do, C5 correction draft, C6 offers, C7 held payment. Spec: docs/APP-SPEC.md §2.
import { state, t, api, inr, pct, esc, icon, on, toast, loading, errorBox, onEvents, valueLabel, reasonText, setLang, ago } from "./core.js";

// ---------------------------------------------------------------- phone chrome
function phone(title, back, body) {
  return `<div class="phone-wrap"><div class="phone">
    <div class="ph-head">
      ${back ? `<a class="back" href="${back}" aria-label="${esc(t("common.back"))}">${icon("back")}</a>` : `<span class="disc sm">S</span>`}
      <h1 class="grow">${esc(title)}</h1>
      <div class="seg" role="group" aria-label="Language">
        <button data-lang="en" class="${state.lang === "en" ? "on" : ""}">EN</button>
        <button data-lang="ta" class="${state.lang === "ta" ? "on" : ""}">தமிழ்</button>
      </div>
    </div>
    <div class="ph-body" id="ph">${body}</div>
  </div></div>`;
}
function bindLang(el, rerender) {
  on(el, "[data-lang]", "click", (e, b) => { setLang(b.dataset.lang); rerender(); window.dispatchEvent(new Event("sp-lang")); });
}
const synthChip = () => `<span class="chip warn">${icon("user")} ${esc(t("chip.synthetic_applicant"))}</span>`;
const loanCache = new Map(); // aid -> applicant view of the current decision

async function loanView(aid, fresh = false) {
  if (!fresh && loanCache.has(aid)) return loanCache.get(aid);
  const v = await api("/api/loans/explain", { applicant_id: aid, role: "applicant" });
  loanCache.set(aid, v);
  return v;
}
export function invalidate(aid) { loanCache.delete(aid); }

// ---------------------------------------------------------------- C1 home
export async function home(el, { aid }) {
  const render = async () => {
    el.innerHTML = phone(t("app.name"), null, loading());
    bindLang(el, render);
    try {
      const h = await api(`/api/customers/${aid}/home`);
      const cards = h.cards.map((c) => {
        if (c.kind === "loan") return `<a class="action" href="#/c/${aid}/loan"><span class="disc ${c.outcome === "denied" ? "red" : ""}">${icon("file")}</span>
          <span class="grow"><span class="t">${esc(t("home.card.loan"))} · ${inr(c.amount)}</span><br>
          <span class="s">${esc(t(c.outcome === "denied" ? "home.card.loan.denied" : "home.card.loan.approved"))}</span>
          ${c.has_error ? `<br><span class="chip warn">${icon("alert")} ${esc(t("home.card.loan.error"))}</span>` : ""}</span>
          <span class="chev">${icon("chevron")}</span></a>`;
        if (c.kind === "offers") return `<a class="action" href="#/c/${aid}/offers"><span class="disc">${icon("tag")}</span>
          <span class="grow"><span class="t">${esc(t("home.card.offers"))}</span><br><span class="s">${esc(t("home.card.offers.body", { n: c.n_eligible }))}</span>
          ${c.steering_flag ? `<br><span class="chip warn">${esc(t("home.card.offers.flag"))}</span>` : ""}</span><span class="chev">${icon("chevron")}</span></a>`;
        if (c.kind === "applications") return c.items.length ? `<div class="card tight"><b>${esc(t("apply.mine"))}</b>${c.items.map((x) => `
          <a class="row spread" href="#/c/${aid}/apply?ref=${encodeURIComponent(x.ref)}" style="margin-top:.4rem"><span class="mono small">${esc(x.ref)}</span>
          <span class="chip ${x.status === "accepted" ? "navy" : x.outcome === "denied" ? "red" : "outline"}">${esc(t("apply.status." + (x.status === "decided" ? x.outcome : x.status)))}</span></a>`).join("")}</div>` : "";
        if (c.kind === "payment") return `<a class="action" href="#/c/${aid}/payment"><span class="disc warn">${icon("shield")}</span>
          <span class="grow"><span class="t">${esc(t("home.card.payment"))} · ${inr(c.amount)}</span><br><span class="s">${esc(t("home.card.payment.held"))}</span></span><span class="chev">${icon("chevron")}</span></a>`;
        return "";
      }).join("");
      const tickets = h.tickets.length ? `<div class="card"><h3>${esc(t("home.tickets"))}</h3>${h.tickets.map((x) => `
        <div class="row spread"><span class="mono">${x.ticket_id}</span><span class="chip ${x.status === "resolved" ? "navy" : "outline"}">${esc(t("home.ticket." + x.status))}</span></div>`).join("")}</div>` : "";
      document.getElementById("ph").innerHTML = `
        <div class="row"><span class="disc">${esc(h.name[0])}</span><div class="grow"><h2>${esc(t("home.hello", { name: h.name }))}</h2><span class="muted">${esc(t("home.sub"))}</span></div></div>
        ${synthChip()}
        <a class="action" href="#/c/${aid}/apply"><span class="disc">${icon("plus")}</span><span class="grow"><span class="t">${esc(t("apply.cta"))}</span><br>
          <span class="s">${esc(t("apply.cta.sub"))}</span></span><span class="chev">${icon("chevron")}</span></a>
        <a class="action" href="#/c/${aid}/programs"><span class="disc">${icon("wallet")}</span><span class="grow"><span class="t">${esc(t("prog.cta"))}</span><br>
          <span class="s">${esc(t("prog.cta.sub"))}</span></span><span class="chev">${icon("chevron")}</span></a>
        <div class="stack">${cards}</div>${tickets}
        ${secCard()}
        ${!h.cards.some((c) => c.kind === "payment") ? `<a class="action" href="#/c/${aid}/payment"><span class="disc grey">${icon("shield")}</span><span class="grow"><span class="t">${esc(t("home.card.payment"))}</span></span><span class="chev">${icon("chevron")}</span></a>` : ""}`;
    } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
  };
  render();
  const off = onEvents((ev) => { if (ev.body.applicant_id === aid && ev.kind.startsWith("ticket")) { invalidate(aid); render(); } });
  return off;
}

function secCard() {
  const me = state.me.customer;
  if (!me) return "";
  const hist = (me.history || []).slice(0, 4);
  return `<details class="card tight"><summary>${icon("lock")} ${esc(t("sec.title"))}</summary>
    <dl class="kv small" style="margin-top:.5rem"><dt>${esc(t("sec.mobile"))}</dt><dd class="mono">${esc(me.mobile || "")}</dd>
      <dt>${esc(t("sec.last"))}</dt><dd>${me.last_sign_in ? esc(new Date(me.last_sign_in * 1000).toLocaleString(state.lang === "ta" ? "ta-IN" : "en-IN")) : esc(t("sec.first"))}</dd></dl>
    <ul class="small plain">${hist.map((h) => `<li>${h.ok ? icon("check") : icon("x")} ${esc(t("sec.event." + h.step))} · ${esc(ago(h.ts))}</li>`).join("")}</ul>
    <p class="small muted">${esc(t("sec.notyou"))}</p></details>`;
}

// ---------------------------------------------------------------- C2 loan decision
export async function loan(el, { aid }) {
  const render = async () => {
    el.innerHTML = phone(t("loan.title"), `#/c/${aid}`, loading());
    bindLang(el, render);
    try {
      const v = await loanView(aid);
      const denied = v.outcome === "denied";
      const err = v.error_suspects.find((s) => s.matters) || null;
      const reasons = v.reasons.map((r) => `
        <div class="reason ${r.status}">
          <span class="num">${r.rank}</span>
          <div class="grow">
            <div>${esc(reasonText(r))}</div>
            <div class="row wrap small" style="margin-top:.3rem">
              <span class="muted">${esc(r.share_rounded >= 0.1 ? t("loan.share", { pct: Math.round(r.share_rounded * 100) }) : t("loan.share.small"))}</span>
              <button class="badge-btn" data-info="${r.status}" aria-expanded="false"><span class="chip ${r.status === "confirmed" ? "navy" : ""}">${r.status === "confirmed" ? icon("check") : ""} ${esc(t(r.status === "confirmed" ? "loan.badge.confirmed" : "loan.badge.greyed"))}</span></button>
            </div>
            <div class="help small hidden" data-infobox>${esc(t(r.status === "confirmed" ? "loan.badge.info" : "loan.greyed.info"))}</div>
          </div>
        </div>`).join("");
      document.getElementById("ph").innerHTML = `
        ${synthChip()}
        <div class="card ${denied ? "" : "note-navy"}">
          <div class="row"><span class="disc ${denied ? "red" : ""}">${icon(denied ? "x" : "check")}</span>
          <div class="grow"><h2>${esc(t(denied ? "loan.denied.head" : "loan.approved.head", { amount: inr(v.application.loan_amount) }))}</h2>
          <span class="muted">${esc(t(denied ? "loan.denied.sub" : "loan.approved.sub"))}</span></div></div>
        </div>
        ${err ? `<div class="note-warn"><div class="row"><span class="disc warn sm">${icon("alert")}</span><b>${esc(t("loan.error.head"))}</b></div>
          <p style="margin-top:.5rem">${esc(t("rule." + err.rule_id))}</p>
          <p><b>${esc(t(err.redecision_outcome === "approved" ? "loan.error.effect" : "loan.error.effect_no"))}</b></p>
          <a class="btn block" href="#/c/${aid}/act?tab=correct">${esc(t("act.correct.btn"))}</a></div>` : ""}
        <div class="card"><h3>${esc(t("loan.reasons"))}</h3><div class="stack">${reasons || `<p class="muted">–</p>`}</div>
          ${v.many_small_factors ? `<div class="help small" style="margin-top:.8rem">${esc(t("loan.many_small"))}</div>` : ""}</div>
        <div class="stack">
          ${denied ? `<a class="action" href="#/c/${aid}/act"><span class="disc sm">${icon("edit")}</span><span class="t grow">${esc(t("loan.btn.act"))}</span><span class="chev">${icon("chevron")}</span></a>` : ""}
          ${err ? `<a class="action" href="#/c/${aid}/draft"><span class="disc sm">${icon("file")}</span><span class="t grow">${esc(t("loan.btn.draft"))}</span><span class="chev">${icon("chevron")}</span></a>` : ""}
        </div>
        <p class="small muted">${esc(t("loan.model", { model: v.model_label }))}<br>${esc(t("loan.record"))}: <span class="mono">${esc((v.record_hash || "").slice(0, 16))}…</span></p>`;
      on(document.getElementById("ph"), "[data-info]", "click", (e, b) => {
        const box = b.closest(".grow").querySelector("[data-infobox]");
        box.classList.toggle("hidden");
        b.setAttribute("aria-expanded", String(!box.classList.contains("hidden")));
      });
    } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
  };
  render();
  return onEvents((ev) => { if (ev.kind === "ticket_updated" && ev.body.applicant_id === aid) { invalidate(aid); render(); } });
}

// ---------------------------------------------------------------- field formatting (used by C4)
function fmtField(f, v) {
  if (v == null) return "–";
  if (f === "occupation") return t("occupation." + v);
  if (f === "income_proof") return valueLabel(v);
  if (["monthly_income", "avg_monthly_balance", "loan_amount"].includes(f)) return inr(v);
  if (f === "foir_after_loan" || f === "income_regularity") return pct(v);
  if (f === "card_utilisation_pct") return Math.round(v) + "%";
  if (f === "max_dpd_12m") return typeof v === "string" ? (v === "0" ? t("fieldval.dpd_bucket_12m.0") : valueLabel(v)) : String(v);
  if (/months/.test(f)) return `${Math.round(v)} ${t("common.months")}`;
  return String(v);
}
// ---------------------------------------------------------------- C4 what can I do
export async function act(el, { aid, tab }) {
  let current = tab || "correct";
  const render = async () => {
    el.innerHTML = phone(t("act.title"), `#/c/${aid}/loan`, loading());
    bindLang(el, render);
    try {
      const v = await loanView(aid);
      const ph = document.getElementById("ph");
      const suspects = v.error_suspects;
      const left = `<p class="small muted" id="left">${esc(v.rechecks_left > 0 ? t("act.checks_left", { n: v.rechecks_left }) : t("act.no_checks"))}</p>`;
      const correct = suspects.length ? suspects.map((s) => `
        <div class="card" data-sid="${s.suspect_id}">
          <p>${esc(t("rule." + s.rule_id))}</p>
          <dl class="kv small"><dt>${esc(t("draft.reported"))}</dt><dd>${esc(fieldVal(s.field, s.observed))}</dd>
            <dt>${esc(t("draft.statement"))}</dt><dd>${esc(fieldVal(s.field, s.plausible))}</dd></dl>
          <button class="btn block" data-check="${s.suspect_id}" style="margin-top:.7rem">${icon("refresh")} ${esc(t("act.correct.btn"))}</button>
          <div data-result></div>
        </div>`).join("") : `<div class="help">${esc(t("act.no_entry"))}</div>`;
      const months = v.application.loan_tenure_months, amount = v.application.loan_amount;
      const scen = v.scenarios.slice().sort((a, b) => (a.outcome === "approved" ? -1 : 1) - (b.outcome === "approved" ? -1 : 1)).slice(0, 6);
      const change = `
        ${v.fix ? `<div class="note-navy"><b>${esc(t("act.fix"))}</b><p class="small">${esc(t("act.fix.body"))}</p>
          ${v.fix.changes.map((c) => `<div>${esc(t("feature." + c.field))}: <s>${esc(fmtField(c.field, c.from))}</s> → <b>${esc(fmtField(c.field, c.to))}</b></div>`).join("")}
          <p class="small muted" style="margin-top:.4rem">${esc(t("act.valid"))}</p></div>` : ""}
        <div class="card"><p class="small muted">${esc(t("act.change.body"))}</p>
          <label class="f"><span>${esc(t("act.change.amount"))}: <b id="amtv">${inr(amount)}</b></span>
            <input type="range" id="amt" min="25000" max="${amount}" step="5000" value="${amount}"></label>
          <label class="f" style="margin-top:.6rem"><span>${esc(t("act.change.months"))}</span>
            <select id="mon">${[6, 12, 18, 24, 36, 48, 60].map((m) => `<option value="${m}" ${m === months ? "selected" : ""}>${m} ${esc(t("common.months"))}</option>`).join("")}</select></label>
          <button class="btn block" id="chk" style="margin-top:.7rem">${icon("refresh")} ${esc(t("act.change.btn"))}</button>
          <div id="cres"></div></div>
        ${scen.length ? `<div class="card tight"><table class="t"><tr><th>${esc(t("act.change.amount"))}</th><th>${esc(t("act.change.months"))}</th><th>${esc(t("act.installment"))}</th><th></th></tr>
          ${scen.map((s) => `<tr><td>${inr(s.amount)}</td><td>${s.months}</td><td>${inr(s.installment)}</td><td>${s.outcome === "approved" ? `<span class="chip navy">${icon("check")}</span>` : `<span class="chip">–</span>`}</td></tr>`).join("")}</table>
          <p class="small muted" style="margin-top:.4rem">${esc(t("act.valid"))}</p></div>` : ""}`;
      ph.innerHTML = `
        <div class="tabs" role="tablist">
          <button role="tab" data-tab="correct" class="${current === "correct" ? "on" : ""}">${esc(t("act.tab.correct"))}</button>
          <button role="tab" data-tab="change" class="${current === "change" ? "on" : ""}">${esc(t("act.tab.change"))}</button>
        </div>${left}
        <div class="stack">${current === "correct" ? correct : change}</div>
        ${current === "correct" && suspects.some((s) => s.matters) ? `<a class="btn ghost block" href="#/c/${aid}/draft">${icon("file")} ${esc(t("loan.btn.draft"))}</a>` : ""}`;
      on(ph, "[data-tab]", "click", (e, b) => { current = b.dataset.tab; render(); });
      const showResult = (box, r) => {
        if (!r.ok) { box.innerHTML = `<div class="help small" style="margin-top:.6rem">${esc(t("act.result.range"))}</div>`; return; }
        const ok = r.after === "approved";
        box.innerHTML = `<div class="${ok ? "note-navy" : "help"}" style="margin-top:.6rem"><b>${icon(ok ? "check" : "x")} ${esc(t(ok ? "act.result.approved" : "act.result.denied"))}</b>
          <div class="small muted">${esc(t("act.valid"))} <span class="mono">${esc(r.record_hash.slice(0, 10))}…</span></div></div>`;
        v.rechecks_left = r.rechecks_left;
        const l = document.getElementById("left");
        if (l) l.textContent = r.rechecks_left > 0 ? t("act.checks_left", { n: r.rechecks_left }) : t("act.no_checks");
      };
      const run = async (btn, box, body) => {
        btn.disabled = true; box.innerHTML = loading();
        try { showResult(box, await api("/api/loans/recheck", { decision_id: v.decision_id, role: "applicant", ...body })); }
        catch (e) { box.innerHTML = e.status === 429 ? `<div class="help small">${esc(t("act.no_checks"))}</div>` : errorBox(e); }
        btn.disabled = false;
      };
      on(ph, "[data-check]", "click", (e, b) => run(b, b.parentElement.querySelector("[data-result]"), { suspect_id: b.dataset.check }));
      const amt = document.getElementById("amt");
      if (amt) {
        amt.addEventListener("input", () => { document.getElementById("amtv").textContent = inr(+amt.value); });
        document.getElementById("chk").addEventListener("click", (e) => run(e.currentTarget, document.getElementById("cres"),
          { amount: +amt.value, months: +document.getElementById("mon").value }));
      }
    } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
  };
  render();
}
function fieldVal(field, v) {
  const k = `fieldval.${field}.${v}`;
  const s = t(k);
  if (s !== k) return s;
  if (field === "outstanding") return inr(v);
  return String(v);
}

// ---------------------------------------------------------------- C5 correction draft + live status
export async function draft(el, { aid }) {
  const render = async () => {
    el.innerHTML = phone(t("draft.title"), `#/c/${aid}/loan`, loading());
    bindLang(el, render);
    try {
      const v = await loanView(aid);
      const p = await api(`/api/loans/decisions/${v.decision_id}/packet`);
      const tickets = await api(`/api/grievances?applicant_id=${aid}`);
      const tk = tickets.find((x) => x.decision_id === v.decision_id) || tickets[0];
      const ph = document.getElementById("ph");
      const steps = ["open", "waiting", "resolved"];
      const reached = tk ? steps.indexOf(tk.status) : -1;
      ph.innerHTML = `
        <p class="muted">${esc(t("draft.sub"))}</p>
        <div class="card"><span class="chip warn">DRAFT</span>
          <dl class="kv small" style="margin-top:.6rem">
            <dt>${esc(t("draft.entry"))}</dt><dd>${esc(t("kind." + p.entry.kind))} · <span class="mono">${esc(p.entry.tradeline_id)}</span></dd>
            <dt>${esc(t("draft.reported"))}</dt><dd>${esc(fieldVal(p.entry.field, p.entry.reported))}</dd>
            <dt>${esc(t("draft.statement"))}</dt><dd>${esc(fieldVal(p.entry.field, p.entry.evidence_value))}</dd>
            <dt>${esc(t("draft.effect"))}</dt><dd>${esc(t("outcome." + p.effect))}</dd>
          </dl>
          <div class="help small" style="margin-top:.6rem"><b>${esc(t("draft.evidence"))}</b><br>${p.evidence.map((e) => `${esc(e.month || "")} · ${inr(e.amount ?? e.closing_balance)}`).join("<br>")}</div>
          <p class="small" style="margin-top:.6rem"><b>${esc(t("draft.route"))}</b><br>${esc(t("draft.route.body"))}</p>
        </div>
        <a class="btn ghost block" href="/api/loans/decisions/${v.decision_id}/packet.pdf" download>${icon("download")} ${esc(t("draft.download"))}</a>
        ${tk ? `<div class="card ${tk.status === "resolved" ? "note-navy" : ""}" id="tk"><div class="row spread"><b>${esc(t("draft.status"))}</b><span class="mono">${esc(tk.ticket_id)}</span></div>
            <ul class="timeline" style="margin-top:.5rem">${steps.map((s, i) => `<li class="${i <= reached || (s === "resolved" && tk.status === "resolved") ? "done" : ""}"><span class="dot"></span>${esc(t("draft.status." + s))}</li>`).join("")}</ul>
            ${tk.resolution === "corrected" ? `<p style="margin-top:.5rem"><b>${esc(t("draft.status.corrected", { outcome: t("outcome." + tk.new_outcome) }))}</b></p>` : ""}
            ${tk.resolution === "rejected" ? `<p style="margin-top:.5rem">${esc(t("draft.status.rejected"))}</p>` : ""}
          </div>`
        : `<button class="btn block" id="send">${icon("send")} ${esc(t("draft.send"))}</button>`}`;
      const send = document.getElementById("send");
      if (send) send.addEventListener("click", async () => {
        send.disabled = true;
        try { const tk2 = await api("/api/grievances", { decision_id: v.decision_id }); toast(t("draft.sent", { id: tk2.ticket_id })); render(); }
        catch (e) { send.disabled = false; toast(e.message); }
      });
    } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
  };
  render();
  return onEvents((ev) => { if (ev.kind === "ticket_updated" && ev.body.applicant_id === aid) { invalidate(aid); render(); } });
}

// ---------------------------------------------------------------- C6 offers
export async function offers(el, { aid }) {
  let chosen = null, cheapestOnly = false;
  const render = async () => {
    el.innerHTML = phone(t("offers.title"), `#/c/${aid}`, loading());
    bindLang(el, render);
    try {
      const r = await api("/api/offers/rank", { applicant_id: aid, role: "applicant" });
      const byId = Object.fromEntries(r.offers.map((o) => [o.id, o]));
      const eligible = r.disclosed_order.map((id) => byId[id]);
      const shown = r.shown_order;
      const inel = r.offers.filter((o) => !o.eligible);
      const list = (cheapestOnly ? eligible.slice(0, 1) : eligible).map((o, i) => `
        <div class="card ${i === 0 ? "note-navy" : ""}">
          <div class="row spread"><b>${esc(t("product." + o.id))}</b>${i === 0 ? `<span class="chip navy">1</span>` : `<span class="chip">${i + 1}</span>`}</div>
          <div style="font-size:1.4em;font-weight:700;color:var(--primary)">${inr(o.total_cost_inr)}</div>
          <div class="small muted">${esc(t("offers.cost", { m: r.months }))} · ${esc(t("offers.emi", { emi: inr(o.emi_inr) }))} · ${esc(t("offers.apr", { apr: o.apr_pct, fee: inr(o.fee_inr) }))}</div>
          ${o.suitability_warnings.map((w) => `<div class="small" style="margin-top:.3rem">${icon("alert")} ${esc(t("offers.warning", { w: t("offwarn." + w) }))}</div>`).join("")}
          ${chosen === o.id ? `<div class="help small" style="margin-top:.5rem">${esc(t("offers.applied"))}</div>` : ""}
        </div>`).join("");
      const flag = r.steering_flag && shown.length ? `<div class="note-warn"><b>${icon("alert")} ${esc(t("offers.flag.head"))}</b>
        <p class="small" style="margin-top:.4rem">${esc(t("offers.flag.body", { shown: t("product." + shown[0]), extra: inr(r.extra_cost_inr), cheapest: t("product." + r.disclosed_order[0]) }))}</p>
        <div class="row wrap"><button class="btn sm" id="cheap">${esc(t("offers.btn.cheapest"))}</button><button class="btn sm ghost" id="anyway">${esc(t("offers.btn.anyway"))}</button></div></div>` : "";
      document.getElementById("ph").innerHTML = `
        <p class="muted small">${esc(t("offers.sub"))}</p><span class="chip outline">${esc(t("offers.metric"))}</span>
        ${flag}
        ${eligible.length ? `<div class="stack">${list}</div>` : `<div class="help">${esc(t("offers.none"))}</div>`}
        ${!r.steering_flag && eligible.length ? `<button class="btn ghost block" id="cheap">${esc(t("offers.btn.cheapest"))}</button>` : ""}
        ${inel.length ? `<div class="card tight"><b>${esc(t("offers.not_eligible"))}</b>${inel.map((o) => `<div style="margin-top:.4rem">${esc(t("product." + o.id))}<div class="small muted">${o.failed_rules.map((x) => esc(t("offers.rule", { rule: t("offrule." + x) }))).join("<br>")}</div></div>`).join("")}</div>` : ""}`;
      const c = document.getElementById("cheap");
      if (c) c.addEventListener("click", () => { cheapestOnly = !cheapestOnly; render(); });
      const a = document.getElementById("anyway");
      if (a) a.addEventListener("click", () => { chosen = shown[0]; cheapestOnly = false; render(); });
    } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
  };
  render();
}

// ---------------------------------------------------------------- C7 held payment (fraud engine is pluggable)
export async function payment(el, { aid }) {
  let stage = "paused";
  const render = async () => {
    el.innerHTML = phone(t("pay.title"), `#/c/${aid}`, loading());
    bindLang(el, render);
    const ph = () => document.getElementById("ph");
    let p;
    try { p = await api(`/api/fraud/customer/${aid}`); }
    catch (e) { ph().innerHTML = `<div class="help">${esc(t("pay.unavailable"))}</div>`; return; }
    if (stage === "paused") {
      ph().innerHTML = `<div class="card"><div class="row"><span class="disc warn">${icon("shield")}</span><h2 class="grow">${esc(t("pay.paused"))}</h2></div>
        <dl class="kv" style="margin-top:.7rem"><dt>${esc(p.payee || "")}</dt><dd>${inr(p.amount)}</dd></dl>
        <p class="muted" style="margin-top:.5rem">${esc(t("pay.paused.body"))}</p></div>
        <button class="btn block" id="me">${esc(t("pay.me"))}</button><button class="btn red block" id="notme">${esc(t("pay.not_me"))}</button>`;
      document.getElementById("me").onclick = () => { stage = "otp"; render(); };
      document.getElementById("notme").onclick = async () => { await api("/api/fraud/report", { txn_id: p.txn_id }); stage = "blocked"; render(); };
    } else if (stage === "otp") {
      ph().innerHTML = `<div class="card"><label class="f"><span>${esc(t("pay.otp"))}</span><input type="text" id="otp" inputmode="numeric" maxlength="6" autocomplete="one-time-code"></label>
        <p class="small muted">${esc(t("pay.otp.hint"))}</p><button class="btn block" id="vf">${esc(t("pay.verify"))}</button></div>`;
      document.getElementById("vf").onclick = async () => {
        const otp = document.getElementById("otp").value;
        if (!/^\d{6}$/.test(otp)) { toast(t("pay.otp.hint")); return; }
        const r = await api("/api/fraud/verify", { txn_id: p.txn_id, otp, lang: state.lang });
        stage = { reasons: r.reasons || [] }; render();
      };
    } else if (stage === "blocked") {
      ph().innerHTML = `<div class="note-red"><b>${esc(t("pay.blocked"))}</b><p class="small" style="margin-top:.4rem">${esc(t("pay.blocked.body"))}</p></div>`;
    } else {
      ph().innerHTML = `<div class="note-navy"><b>${icon("check")} ${esc(t("pay.released"))}</b></div>
        <div class="card"><h3>${esc(t("pay.why"))}</h3>${stage.reasons.slice(0, 2).map((x, i) => `<div class="reason"><span class="num">${i + 1}</span><div class="grow">${esc(x["text_" + state.lang] || x.text_en || x.text)}</div></div>`).join("")}</div>`;
    }
  };
  render();
}

// ---------------------------------------------------------------- C8 online loan application
// Steps: details -> loan and quote -> consents -> review and sign with a code -> decision (and KFS).
export async function apply(el, { aid }) {
  const ref0 = new URLSearchParams(location.hash.split("?")[1] || "").get("ref");
  let pre = null, step = ref0 ? 5 : 1, f = null, consents = {}, quote = null, challenge = null, result = null, err = "", accChallenge = null;
  const STEPS = ["apply.s1", "apply.s2", "apply.s3", "apply.s4", "apply.s5"];
  const lockedLabel = (k, v) => k === "occupation" ? t("occupation." + v) : k === "city_tier" ? t("apply.tier", { n: v }) : String(v);
  const sms = (c) => c && c.demo_code ? `<div class="sms" role="status"><div class="small muted">${esc(t("auth.sms.label"))}</div><div>${esc(t("apply.sms", { code: c.demo_code }))}</div></div>` : "";
  const quoteBox = (q) => q ? `<div class="card soft"><dl class="kv small">
      <dt>${esc(t("kfs.emi"))}</dt><dd><b>${inr(q.emi_inr)}</b></dd><dt>${esc(t("kfs.rate"))}</dt><dd>${q.rate_pct}%</dd>
      <dt>${esc(t("kfs.apr"))}</dt><dd><b>${q.apr_pct}%</b></dd><dt>${esc(t("kfs.fee"))}</dt><dd>${inr(q.fee_inr)}</dd>
      <dt>${esc(t("kfs.interest"))}</dt><dd>${inr(q.interest_inr)}</dd><dt>${esc(t("kfs.total"))}</dt><dd><b>${inr(q.total_repayable_inr)}</b></dd></dl>
      <p class="small muted">${esc(t("kfs.apr.note"))}</p></div>` : "";
  let qTimer = null;
  const refreshQuote = () => {
    clearTimeout(qTimer);
    qTimer = setTimeout(async () => {
      try { quote = await api("/api/apply/quote", { amount: f.loan_amount, months: f.loan_tenure_months }); const b = document.getElementById("qb"); if (b) b.innerHTML = quoteBox(quote); }
      catch { /* keep last */ }
    }, 200);
  };

  const body = () => {
    const bar = `<ol class="steps small" aria-label="${esc(t("apply.title"))}">${STEPS.map((k, i) => `<li class="${i + 1 === step ? "on" : i + 1 < step ? "done" : ""}">${esc(t(k))}</li>`).join("")}</ol>`;
    const e = err ? `<div class="note-red" role="alert">${esc(err)}</div>` : "";
    if (step === 1) return bar + e + `
      <p class="muted small">${esc(t("apply.s1.sub"))}</p>
      <div class="card tight"><b>${icon("lock")} ${esc(t("apply.locked"))}</b>
        <dl class="kv small">${Object.entries(pre.locked).map(([k, v]) => `<dt>${esc(t("apply.f." + k))}</dt><dd>${esc(lockedLabel(k, v))}</dd>`).join("")}</dl>
        <p class="small muted">${esc(t("apply.locked.why"))}</p></div>
      <form id="af" class="stack">
        <label>${esc(t("apply.f.monthly_income"))}<input type="number" name="monthly_income" min="${pre.limits.monthly_income[0]}" max="${pre.limits.monthly_income[1]}" step="1" value="${f.monthly_income}" required></label>
        <label>${esc(t("apply.f.work_tenure_months"))}<input type="number" name="work_tenure_months" min="0" max="480" value="${f.work_tenure_months}" required></label>
        <label>${esc(t("apply.f.income_proof"))}<select name="income_proof">${pre.proofs.map((x) => `<option value="${x}" ${x === f.income_proof ? "selected" : ""}>${esc(t("proof." + x))}</option>`).join("")}</select></label>
        <button class="btn block">${esc(t("common.next"))}</button></form>`;
    if (step === 2) return bar + e + `
      <form id="af" class="stack">
        <label>${esc(t("apply.f.loan_amount"))} <b id="amt">${inr(f.loan_amount)}</b><input type="range" name="loan_amount" min="25000" max="1000000" step="5000" value="${f.loan_amount}"></label>
        <label>${esc(t("apply.f.loan_tenure_months"))} <b id="mo">${f.loan_tenure_months} ${esc(t("common.months"))}</b><input type="range" name="loan_tenure_months" min="6" max="60" step="6" value="${f.loan_tenure_months}"></label>
        <label>${esc(t("apply.f.purpose"))}<select name="purpose">${pre.purposes.map((x) => `<option value="${x}" ${x === f.purpose ? "selected" : ""}>${esc(t("purpose." + x))}</option>`).join("")}</select></label>
        <div id="qb">${quoteBox(quote)}</div>
        <div class="row"><button type="button" class="btn ghost" data-back>${esc(t("common.back"))}</button><button class="btn grow">${esc(t("common.next"))}</button></div></form>`;
    if (step === 3) return bar + e + `
      <p class="muted small">${esc(t("apply.s3.sub"))}</p>
      <form id="af" class="stack">${Object.entries(pre.consents).map(([k, c]) => `
        <label class="consent"><input type="checkbox" name="${k}" ${consents[k] ? "checked" : ""}>
          <span><b>${esc(t("consent." + k))}</b> ${c.required ? `<span class="chip outline">${esc(t("apply.required"))}</span>` : `<span class="chip">${esc(t("apply.optional"))}</span>`}
          <br><span class="small muted">${esc(t("consent." + k + ".why"))}</span></span></label>`).join("")}
        <p class="small muted">${esc(t("apply.consent.withdraw", { v: pre.consent_version }))}</p>
        <div class="row"><button type="button" class="btn ghost" data-back>${esc(t("common.back"))}</button><button class="btn grow">${esc(t("common.next"))}</button></div></form>`;
    if (step === 4) return bar + e + `
      <div class="card tight"><dl class="kv small">
        <dt>${esc(t("apply.f.loan_amount"))}</dt><dd>${inr(f.loan_amount)}</dd><dt>${esc(t("apply.f.loan_tenure_months"))}</dt><dd>${f.loan_tenure_months} ${esc(t("common.months"))}</dd>
        <dt>${esc(t("apply.f.purpose"))}</dt><dd>${esc(t("purpose." + f.purpose))}</dd><dt>${esc(t("apply.f.monthly_income"))}</dt><dd>${inr(f.monthly_income)}</dd>
        <dt>${esc(t("apply.f.income_proof"))}</dt><dd>${esc(t("proof." + f.income_proof))}</dd>
        <dt>${esc(t("apply.consents"))}</dt><dd>${Object.entries(consents).filter(([, v]) => v).map(([k]) => esc(t("consent." + k))).join(", ")}</dd></dl></div>
      ${quoteBox(quote)}
      ${challenge ? `<p>${esc(t("auth.code.sent", { to: challenge.sent_to }))}</p>${sms(challenge)}
        <form id="cf" class="stack"><label>${esc(t("auth.code"))}<input name="code" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="one-time-code"></label>
        <button class="btn block">${icon("check")} ${esc(t("apply.sign"))}</button></form>`
      : `<p class="small muted">${esc(t("apply.sign.sub"))}</p><div class="row"><button type="button" class="btn ghost" data-back>${esc(t("common.back"))}</button>
        <button class="btn grow" id="getcode">${icon("lock")} ${esc(t("apply.getcode"))}</button></div>`}
      <div class="note small">${icon("shield")} ${esc(t("auth.warn"))}</div>`;
    // step 5: the result
    const a = result;
    const tl = `<ul class="timeline">${a.timeline.map((x) => `<li class="done"><span class="dot"></span>${esc(t("apply.tl." + (x.step.startsWith("consent_withdrawn") ? "withdrawn" : x.step)))} <span class="small muted">${esc(x.at.replace("T", " ").slice(0, 16))}</span></li>`).join("")}</ul>`;
    const consentsList = `<details class="card tight"><summary>${esc(t("apply.consents"))}</summary>${Object.entries(a.consents).filter(([, c]) => c.given).map(([k, c]) => `
      <div class="row spread" style="margin-top:.4rem"><span class="small">${esc(t("consent." + k))}<br><span class="muted">${c.withdrawn ? esc(t("apply.consent.withdrawn_at", { at: c.withdrawn.slice(0, 16).replace("T", " ") })) : esc(t("apply.consent.given_at", { at: c.at.slice(0, 16).replace("T", " "), v: c.version }))}</span></span>
      ${c.withdrawn ? "" : `<button class="btn sm ghost" data-withdraw="${k}">${esc(t("apply.consent.withdraw_btn"))}</button>`}</div>`).join("")}</details>`;
    let out = `<div class="card ${a.outcome === "approved" ? "note-navy" : ""}"><div class="row spread"><b>${esc(t("apply.ref"))}</b><span class="mono">${esc(a.ref)}</span></div>
      <h2 style="margin-top:.4rem">${esc(t("apply.status." + (a.status === "decided" ? a.outcome : a.status)))}</h2>${tl}</div>` + e;
    if (a.outcome === "denied") {
      out += `<div class="help">${esc(t("apply.denied.body"))}</div><a class="btn block" href="#/c/${aid}/loan">${esc(t("apply.denied.why"))}</a>`;
    } else if (a.kfs) {
      const k = a.kfs;
      out += `<div class="card"><h3>${esc(t("kfs.title"))}</h3><p class="small muted">${esc(t("kfs.sub"))}</p><dl class="kv small">
        <dt>${esc(t("kfs.lender"))}</dt><dd>${esc(k.lender)}</dd><dt>${esc(t("kfs.amount"))}</dt><dd>${inr(k.amount_inr)}</dd>
        <dt>${esc(t("kfs.net"))}</dt><dd>${inr(k.net_disbursed_inr)}</dd><dt>${esc(t("apply.f.loan_tenure_months"))}</dt><dd>${k.months} ${esc(t("common.months"))}</dd>
        <dt>${esc(t("kfs.emi"))}</dt><dd><b>${inr(k.emi_inr)}</b></dd><dt>${esc(t("kfs.rate"))}</dt><dd>${k.rate_pct}%</dd>
        <dt>${esc(t("kfs.apr"))}</dt><dd><b>${k.apr_pct}%</b></dd><dt>${esc(t("kfs.fee"))}</dt><dd>${inr(k.fee_inr)}</dd>
        <dt>${esc(t("kfs.interest"))}</dt><dd>${inr(k.interest_inr)}</dd><dt>${esc(t("kfs.total"))}</dt><dd><b>${inr(k.total_repayable_inr)}</b></dd>
        <dt>${esc(t("kfs.cooling"))}</dt><dd>${esc(t("kfs.cooling.v", { n: k.cooling_off_days }))}</dd>
        <dt>${esc(t("kfs.recovery"))}</dt><dd>${esc(t("kfs.recovery.v"))}</dd><dt>${esc(t("kfs.grievance"))}</dt><dd>${esc(t("kfs.grievance.v"))}</dd></dl></div>`;
      if (a.status === "accepted") out += `<div class="note-navy"><b>${icon("check")} ${esc(t("apply.accepted"))}</b><p class="small">${esc(t("apply.accepted.body", { d: a.accepted.cooling_off_ends }))}</p></div>`;
      else if (a.status === "decided") out += accChallenge
        ? `<p>${esc(t("auth.code.sent", { to: accChallenge.sent_to }))}</p>${sms(accChallenge)}<form id="acf" class="stack"><label>${esc(t("auth.code"))}<input name="code" inputmode="numeric" pattern="[0-9]{6}" maxlength="6" required autocomplete="one-time-code"></label>
           <button class="btn block">${icon("check")} ${esc(t("apply.accept"))}</button></form>`
        : `<button class="btn block" id="accgo">${icon("lock")} ${esc(t("apply.accept.code"))}</button>`;
    }
    if (a.status === "withdrawn") out += `<div class="note-warn small">${esc(t("apply.withdrawn.body"))}</div>`;
    return out + consentsList + `<p class="small muted">${esc(t("apply.simulated"))}</p>`;
  };

  const render = () => {
    el.innerHTML = phone(t("apply.title"), `#/c/${aid}`, body());
    bindLang(el, render);
    bind();
  };
  const go = (n) => { step = n; err = ""; render(); };

  const bind = () => {
    const af = document.getElementById("af");
    on(el, "[data-back]", "click", () => go(step - 1));
    if (af && step === 1) af.addEventListener("submit", (e) => {
      e.preventDefault();
      const d = new FormData(af);
      f.monthly_income = Number(d.get("monthly_income")); f.work_tenure_months = Number(d.get("work_tenure_months")); f.income_proof = d.get("income_proof");
      go(2); refreshQuote();
    });
    if (af && step === 2) {
      af.addEventListener("input", () => {
        const d = new FormData(af);
        f.loan_amount = Number(d.get("loan_amount")); f.loan_tenure_months = Number(d.get("loan_tenure_months")); f.purpose = d.get("purpose");
        document.getElementById("amt").textContent = inr(f.loan_amount);
        document.getElementById("mo").textContent = `${f.loan_tenure_months} ${t("common.months")}`;
        refreshQuote();
      });
      af.addEventListener("submit", (e) => { e.preventDefault(); go(3); });
    }
    if (af && step === 3) af.addEventListener("submit", (e) => {
      e.preventDefault();
      const d = new FormData(af);
      consents = Object.fromEntries(Object.keys(pre.consents).map((k) => [k, d.get(k) === "on"]));
      const missing = Object.entries(pre.consents).filter(([k, c]) => c.required && !consents[k]);
      if (missing.length) { err = t("apply.consent.missing", { list: missing.map(([k]) => t("consent." + k)).join(", ") }); render(); return; }
      challenge = null; go(4);
    });
    const gc = document.getElementById("getcode");
    if (gc) gc.addEventListener("click", async () => {
      gc.disabled = true;
      try { challenge = await api("/api/apply/sign", { fields: f, consents }); err = ""; } catch (x) { err = x.message; }
      render();
    });
    const cf = document.getElementById("cf");
    if (cf) cf.addEventListener("submit", async (e) => {
      e.preventDefault();
      cf.querySelector("button").disabled = true;
      try {
        result = await api("/api/apply/submit", { challenge_id: challenge.challenge_id, code: String(new FormData(cf).get("code")).trim() });
        invalidate(aid); step = 5; err = "";
        history.replaceState(null, "", `#/c/${aid}/apply?ref=${encodeURIComponent(result.ref)}`);
      } catch (x) { err = x.message; if (x.status === 410 || x.status === 429) challenge = null; }
      render();
    });
    const ag = document.getElementById("accgo");
    if (ag) ag.addEventListener("click", async () => {
      ag.disabled = true;
      try { accChallenge = await api(`/api/apply/${encodeURIComponent(result.ref)}/accept-code`, {}); err = ""; } catch (x) { err = x.message; }
      render();
    });
    const acf = document.getElementById("acf");
    if (acf) acf.addEventListener("submit", async (e) => {
      e.preventDefault();
      try { result = await api(`/api/apply/${encodeURIComponent(result.ref)}/accept`, { challenge_id: accChallenge.challenge_id, code: String(new FormData(acf).get("code")).trim() }); accChallenge = null; err = ""; }
      catch (x) { err = x.message; if (x.status === 410 || x.status === 429) accChallenge = null; }
      render();
    });
    on(el, "[data-withdraw]", "click", async (e, b) => {
      if (!confirm(t("apply.consent.confirm"))) return;
      try { result = await api(`/api/apply/${encodeURIComponent(result.ref)}/consents/${b.dataset.withdraw}/withdraw`, {}); } catch (x) { err = x.message; }
      render();
    });
  };

  el.innerHTML = phone(t("apply.title"), `#/c/${aid}`, loading());
  try {
    if (ref0) { result = await api(`/api/apply/${encodeURIComponent(ref0)}`); }
    else { pre = await api("/api/apply/prefill"); f = { ...pre.fields }; quote = pre.quote; }
    render();
  } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
}

// ---------------------------------------------------------------- C9 programs for you (explained recommendations)
export async function programs(el, { aid }) {
  const render = async () => {
    el.innerHTML = phone(t("prog.title"), `#/c/${aid}`, loading());
    bindLang(el, render);
    try {
      const v = await api("/api/programs/mine");
      const asked = Object.fromEntries(v.consults.map((c) => [c.program_id, c]));
      const reason = (r) => `<li class="reason ${r.confirmed ? "confirmed" : "greyed"}"><span class="grow">${esc(t("prog.r." + r.id, { b: r.bucket ? t("prog.b." + r.bucket) : "" }))}</span>
        <span class="chip ${r.confirmed ? "navy" : ""}">${r.confirmed ? icon("check") + " " + esc(t("prog.tested")) : esc(t("prog.minor"))}</span></li>`;
      document.getElementById("ph").innerHTML = `
        <p class="muted small">${esc(t("prog.sub"))}</p>
        ${v.programs.map((p) => `<div class="card ${p.rank === 1 ? "note-navy" : ""}">
          <div class="row spread"><b>${esc(t("prog.n." + p.id))}</b><span class="chip outline">${esc(t("prog.k." + p.kind))}</span></div>
          <p class="small" style="margin:.3rem 0">${esc(t("prog.d." + p.id))}</p>
          <div class="small"><b>${esc(t("prog.why"))}</b><ul class="plain stack" style="gap:.3rem">${p.reasons.map(reason).join("")}</ul></div>
          ${asked[p.id] ? `<div class="help small">${icon("clock")} ${esc(t("prog.asked." + (asked[p.id].status === "open" ? "open" : asked[p.id].outcome || "closed"), { id: asked[p.id].id }))}</div>`
            : `<button class="btn sm ghost block" data-ask="${p.id}">${icon("user")} ${esc(t("prog.ask"))}</button>`}
          ${p.id === "personal" ? `<a class="btn sm block" href="#/c/${aid}/apply">${esc(t("apply.cta"))}</a>` : ""}
        </div>`).join("") || `<div class="help">${esc(t("prog.none"))}</div>`}
        <div class="note small">${icon("shield")} ${esc(t("prog.never"))}</div>
        <details class="card tight small"><summary>${esc(t("prog.how"))}</summary><p>${esc(t("prog.how.body", { n: v.method.top }))}</p></details>`;
      on(el, "[data-ask]", "click", async (e, b) => {
        b.disabled = true;
        try { const c = await api("/api/programs/consult", { program_id: b.dataset.ask }); toast(t("prog.asked.toast", { id: c.id })); render(); }
        catch (x) { b.disabled = false; toast(x.message); }
      });
    } catch (e) { document.getElementById("ph").innerHTML = errorBox(e); }
  };
  render();
  return onEvents((ev) => { if (ev.kind === "consult" && ev.body.applicant_id === aid) render(); });
}
