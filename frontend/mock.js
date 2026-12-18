"use strict";
// Frontend-only demo. There is no server: this script answers the screens' "/lan/..." requests in the
// browser. Model outputs (scores, reasons, SHAP, LIME, risk book, report) were recorded from the real app
// running on its seeded synthetic data (recorded.json, made by `python -m deploy.record_frontend`).
// Changes you make (decisions, disputes, payments, new applications) are kept in this browser's
// localStorage, so open tabs stay in step. "Reset demo" puts everything back.
(() => {
  const KEY = "spashta-frontend-demo-v1";
  const PASSWORD = "246810";
  const ROLES = ["monitor", "applicant", "banker"];
  const ACCOUNTS = { monitor: "monitor", applicant: "customer", banker: "banker", auditor: "auditor" };
  const TAB = Math.random().toString(16).slice(2);
  const realFetch = window.fetch.bind(window);
  const recorded = realFetch("/recorded.json").then(res => res.json());
  let R;

  const now = () => Date.now();
  const iso = (ms = now()) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, "+00:00");
  const copy = value => (value === undefined ? undefined : JSON.parse(JSON.stringify(value)));
  const hex = n => Array.from(crypto.getRandomValues(new Uint8Array(n)), b => b.toString(16).padStart(2, "0")).join("");
  const code6 = () => String(100000 + Math.floor(Math.random() * 900000));

  class Fail extends Error {
    constructor(status, detail) { super(detail); this.status = status; this.detail = detail; }
  }
  const fail = (status, detail) => { throw new Fail(status, detail); };

  // ---------- state kept in localStorage ----------
  function fresh() {
    const cases = {}, order = [];
    for (const [id, item] of Object.entries(R.cases)) {
      order.push(id);
      cases[id] = { id, fixture: item.fixture, src: id, staff: false, views: copy({
        applicant: item.applicant, banker: item.banker, monitor: item.monitor }) };
    }
    return {
      v: 1, order, cases, signed: {}, challenges: {}, presence: {}, train: null,
      payments: copy(R.payments.banker),
      consults: copy(R.consults.banker),
    };
  }
  function load() {
    try {
      const raw = JSON.parse(localStorage.getItem(KEY));
      if (raw && raw.v === 1 && raw.recorded_at === R.recorded_at) return raw;
    } catch { /* start fresh */ }
    return { ...fresh(), recorded_at: R.recorded_at };
  }
  const save = S => localStorage.setItem(KEY, JSON.stringify(S));

  // ---------- money: the server's reducing-balance quote, fee included in the APR ----------
  function quote(amount, months, product = "personal") {
    const [annual, fee] = R.products[product] || R.products.personal;
    const monthly = annual / 1200;
    const payment = amount * monthly / (1 - (1 + monthly) ** -months);
    const net = amount - fee;
    let lo = 1e-9, hi = 1.0;
    for (let i = 0; i < 55; i++) {
      const rate = (lo + hi) / 2;
      if (payment * (1 - (1 + rate) ** -months) / rate > net) lo = rate; else hi = rate;
    }
    const total = payment * months;
    const r2 = x => Math.round(x * 100) / 100;
    return { product, amount_inr: Math.trunc(amount), months: Math.trunc(months), rate_pct: annual,
      emi_inr: r2(payment), fee_inr: fee, net_disbursed_inr: Math.trunc(net), interest_inr: r2(total - amount),
      total_repayable_inr: r2(total + fee), apr_pct: r2(1200 * (lo + hi) / 2) };
  }
  const disclosure = (inputs, product) => ({ ...quote(inputs.loan_amount, inputs.loan_tenure_months, product),
    lender: "Spashta synthetic bank", synthetic: true, cooling_off_days: 3,
    grievance: "Use the in-app grievance desk.", recovery: "Simulated terms. No money is disbursed." });

  // ---------- payments: the server's rule-based review ----------
  const TYPICAL = 2400, THRESHOLD = 50, POLICY = "payment-review-v1";
  const EXAMPLES = { routine: [1800, "City utilities", true, true, 1], new_payee: [18500, "Metro electronics", false, true, 2],
    unusual_activity: [28000, "Demo market", false, false, 5] };
  function evaluate(amount, knownPayee, knownDevice, recent) {
    const s = [];
    if (amount >= 4 * TYPICAL) s.push({ name: "Unusual payment amount", detail: "At least 4× this profile’s typical payment.", points: 30 });
    if (!knownPayee) s.push({ name: "First payment to this recipient", detail: "Recipient is absent from the profile’s payment history.", points: 25 });
    if (!knownDevice) s.push({ name: "New device", detail: "Device has no prior activity in this synthetic profile.", points: 25 });
    if (recent >= 4) s.push({ name: "Several recent attempts", detail: "At least four attempts in ten minutes.", points: 20 });
    return s;
  }
  function paymentView(item, role) {
    if (role === "monitor") return { id: item.id, status: item.status, score: item.score, timeline: item.timeline };
    const view = { id: item.id, amount: item.amount, recipient: item.recipient, status: item.status,
      timeline: item.timeline, note: item.note };
    if (role === "banker") Object.assign(view, { score: item.score, signals: item.signals, facts: item.facts,
      policy: POLICY, threshold: THRESHOLD });
    return view;
  }
  const paymentStep = (item, step) => ({ ...item, timeline: [...item.timeline, { at: iso(), step }] });

  // ---------- cases ----------
  const SCORING_MS = 6000;
  const STAGES = ["Waiting for the scoring worker", "Scoring on the credit stack", "Testing reasons and repayment scenarios",
    "Running KernelSHAP", "Running LIME"];

  function caseView(c, role) {
    const view = copy(c.views[role === "auditor" ? "banker" : role]);
    if (c.scoredAt && now() < c.scoredAt) {
      const step = Math.min(STAGES.length - 1, Math.floor((now() - c.queuedAt) / (SCORING_MS / STAGES.length)));
      view.status = step === 0 ? "queued" : "scoring";
      view.stage = STAGES[step];
      view.result = null;
      if ("partial_shap" in view) view.partial_shap = null;
    }
    return view;
  }
  function patchCase(c, changes) {
    const at = now() / 1000;
    for (const role of ["applicant", "banker"]) Object.assign(c.views[role], changes, { updated_at: at });
    for (const key of Object.keys(changes)) if (key in c.views.monitor) c.views.monitor[key] = changes[key];
    c.views.monitor.updated_at = at;
  }
  const scored = c => !(c.scoredAt && now() < c.scoredAt);
  const timelineStep = (online, step) => online && { ...online, timeline: [...online.timeline, { step, at: iso() }] };
  const consentValid = online => !online || Object.values(online.consents).every(x => !x.given || !x.withdrawn);

  function startScoring(c) {
    c.queuedAt = now();
    c.scoredAt = now() + SCORING_MS;
    for (const role of ["applicant", "banker"]) {
      const online = c.views[role].online;
      if (online) online.timeline.push({ step: "Model recommendation ready", at: iso(c.scoredAt) });
    }
  }

  function newCase(S, fixture, inputs, online, staff) {
    const tplId = R.templates[fixture] || R.templates.meena;
    const tpl = R.cases[tplId];
    const id = hex(8);
    const base = { id, reference: "SPA-" + id.toUpperCase(), created_at: now() / 1000, updated_at: now() / 1000,
      revision: 1, inputs, decision: null, dispute: null, checks: [], history: [], status: "scored",
      stage: "Explanations complete", online };
    const views = {};
    for (const role of ["applicant", "banker"]) {
      views[role] = { ...copy(tpl[role]), ...copy(base) };
      delete views[role].decision_note;
    }
    views.monitor = { ...copy(tpl.monitor), id, revision: 1, status: "scored", stage: "Explanations complete",
      updated_at: now() / 1000, partial_shap: null };
    const c = { id, fixture, src: tplId, staff: !!staff, views };
    startScoring(c);
    S.cases[id] = c;
    S.order.unshift(id);
    return c;
  }

  function rescore(S, c, inputs, online) {
    const corrected = R.corrected;
    const fixField = corrected && Object.keys(inputs).find(k => k === "max_dpd_12m");
    const useCorrected = c.fixture === "meena" && fixField && inputs.max_dpd_12m === corrected.banker.inputs.max_dpd_12m;
    for (const role of ["applicant", "banker"]) {
      const v = c.views[role];
      const archived = {};
      for (const key of ["revision", "inputs", "status", "result", "decision", "dispute", "checks", "online", "decision_note"]) {
        archived[key] = v[key] === undefined ? null : v[key];
      }
      v.history = [...(v.history || []), archived];
      Object.assign(v, { revision: v.revision + 1, inputs, decision: null, dispute: null, checks: [],
        online: copy(online), status: "scored", stage: "Explanations complete", updated_at: now() / 1000 });
      delete v.decision_note;
      if (useCorrected) v.result = copy(corrected[role].result);
    }
    c.views.monitor.revision = c.views.banker.revision;
    if (useCorrected) { c.views.monitor.result = copy(corrected.monitor.result); c.src = "corrected"; }
    startScoring(c);
  }

  function getCase(S, id, owner) {
    const c = S.cases[id];
    if (!c || (owner === "applicant" && c.staff)) fail(404, "Application not found.");
    return c;
  }

  function part(c, name) {
    if (!scored(c) && name !== "record") fail(409, "Wait until the explanations are complete.");
    const key = c.src === "corrected" ? `corrected/${name}` : `banker/${c.src}/${name}`;
    return copy(R.get[key]);
  }

  // ---------- challenges (simulated one-time codes) ----------
  function challenge(S, purpose, binding, payload) {
    const id = hex(16), code = code6();
    S.challenges[id] = { code, purpose, binding, payload, expires: now() + 180000 };
    return { challenge_id: id, demo_code: code, expires_in: 180 };
  }
  function verify(S, purpose, binding, body) {
    const item = S.challenges[body.challenge_id];
    if (!item || item.purpose !== purpose || item.binding !== binding) fail(400, "This code is not valid.");
    if (item.expires < now()) fail(400, "This code has expired. Request a new one.");
    if (item.code !== body.code) fail(400, "The code does not match.");
    return item;
  }

  // ---------- training (replays the recorded run) ----------
  function training(S) {
    const rec = R.training;
    if (!S.train) return rec;
    const elapsed = now() - S.train;
    const stages = rec.stages.filter(s => s.elapsed_ms <= elapsed);
    const total = rec.elapsed_ms || (rec.stages.at(-1)?.elapsed_ms ?? 0) + 500;
    if (elapsed >= total) return rec;
    return { state: "running", started_at: S.train / 1000, stages, report: null };
  }

  function connections(S) {
    const out = { monitor: 0, applicant: 0, banker: 0 };
    for (const [key, at] of Object.entries(S.presence)) {
      if (now() - at < 10000) out[key.split(":")[0]] += 1;
    }
    return out;
  }

  // ---------- the routes ----------
  function route(S, method, path, query, body) {
    const parts = path.split("/");
    const [role] = parts;
    const need = r => { if (!S.signed[r === "auditor" ? "monitor" : r]) fail(401, "Sign in to this role."); };

    if (path === "demo") return { public: true, password: PASSWORD, accounts: { applicant: "customer", banker: "banker", monitor: "monitor" } };

    // sign-in
    if (parts[1] === "login" && method === "POST") {
      if (parts[2] === "verify") {
        const item = verify(S, "login", role, body);
        delete S.challenges[body.challenge_id];
        S.signed[role] = true;
        return null;
      }
      if (parts[2] === "resend") {
        const old = S.challenges[body.challenge_id];
        if (!old) fail(400, "Sign in again.");
        delete S.challenges[body.challenge_id];
        return challenge(S, "login", role, old.payload);
      }
      if (body.account.trim().toLowerCase() !== ACCOUNTS[role] || body.password !== PASSWORD) {
        fail(401, "The account ID or password is incorrect.");
      }
      if (role === "applicant") return challenge(S, "login", role, { account: body.account });
      S.signed[role === "auditor" ? "monitor" : role] = true;
      return null;
    }
    if (parts[1] === "logout") { need(role); delete S.signed[role === "auditor" ? "monitor" : role]; return null; }
    if (parts[1] === "session") { need(role); return copy(R.get[`${role === "auditor" ? "monitor" : role}/session`]); }
    if (parts[1] === "account") { need(role); return { account: ACCOUNTS[role], role }; }

    need(role);

    if (parts[1] === "state") {
      S.presence[role + ":" + TAB] = now();
      const cases = S.order.map(id => S.cases[id]).filter(c => role !== "applicant" || !c.staff).map(c => caseView(c, role));
      const state = { type: "snapshot", model_ready: true, cases,
        payments: S.payments.map(p => paymentView(p, role)) };
      if (role === "applicant") state.display_name = R.display_name || "";
      if (role === "monitor") Object.assign(state, { training: training(S), connections: connections(S) });
      else state.consults = S.consults.map(item => (role === "banker" ? copy(item) : (({ program, ...rest }) => rest)(item)));
      return state;
    }

    // ----- monitor and auditor -----
    if (path === "monitor/train") {
      if (S.train && training(S).state === "running") fail(409, "Training is already running.");
      S.train = now();
      return { state: "running" };
    }
    if (path === "auditor/overview") return copy(R.get["auditor/overview"]);
    if (path === "auditor/tamper-demo") return copy(R.post["tamper-demo"]);
    if (role === "auditor" && parts[2] === "risk") {
      const c = getCase(S, parts[1]);
      return copy(R.get[c.src === "corrected" ? "corrected/auditor-risk" : `auditor/${c.src}/risk`]);
    }

    // ----- applicant -----
    if (role === "applicant") {
      if (parts[1] === "form") return copy(R.get[`applicant/form?fixture=${query.get("fixture") || "meena"}`]);
      if (parts[1] === "quote") return quote(body.amount, body.months, query.get("product") || "personal");
      if (parts[1] === "offers") return copy(R.post[`offers:${body.fixture || "meena"}`]);
      if (parts[1] === "programs") return copy(R.get["applicant/programs"]);
      if (parts[1] === "sign") {
        if (body.case_id) {
          const c = getCase(S, body.case_id, "applicant");
          if (body.revision !== c.views.banker.revision || !scored(c)) fail(409, "This revision is unavailable for rescore.");
        }
        return challenge(S, "sign", body.case_id || null, body);
      }
      if (parts[1] === "applications") {
        const existing = S.order.map(id => S.cases[id]).find(c => c.requestId === body.request_id);
        if (existing) return { id: existing.id, revision: 1 };
        const draft = verify(S, "sign", null, body).payload;
        delete S.challenges[body.challenge_id];
        const tpl = R.cases[R.templates[draft.fixture || "meena"]].banker.online;
        const online = { ...copy(tpl), fixture: draft.fixture || "meena", purpose: draft.purpose || "other",
          offer: draft.offer || "personal", gold_value: draft.gold_value || 0, willing_to_pledge: !!draft.willing_to_pledge,
          signed_at: iso(), acceptance: null, quote: disclosure(draft.inputs, draft.offer || "personal"),
          timeline: [{ step: "Signed and submitted", at: iso() }] };
        for (const [key, consent] of Object.entries(online.consents)) {
          online.consents[key] = { ...consent, given: !!(draft.consents || {})[key], at: iso(), withdrawn: null };
        }
        const c = newCase(S, draft.fixture || "meena", draft.inputs, online, false);
        c.requestId = body.request_id;
        return { id: c.id, revision: 1 };
      }
      if (parts[1] === "payments") return payments(S, parts, body);
      if (parts[1] === "consults") {
        const programs = R.get["applicant/programs"].programs || [];
        if (!programs.some(p => p.id === body.program_id)) fail(409, "This program is not currently suggested for this profile.");
        const open = S.consults.find(x => x.program_id === body.program_id && x.status === "open");
        if (open) return (({ program, ...rest }) => rest)(copy(open));
        const template = S.consults.find(x => x.program_id === body.program_id) || R.consults.banker[0];
        const officer = Object.entries(R.get).find(([k]) => /^banker\/[^/]+\/programs$/.test(k))?.[1];
        const program = officer?.items?.find(p => p.id === body.program_id) || template?.program;
        const c = body.case_id ? S.cases[body.case_id] : null;
        const item = { id: hex(8), program_id: body.program_id, reference: c ? c.views.banker.reference : null,
          status: "open", outcome: null, note: (body.note || "").trim(), history: [{ at: iso(), step: "Requested" }], program };
        S.consults.unshift(item);
        return (({ program: _, ...rest }) => rest)(copy(item));
      }
      const c = getCase(S, parts[1], "applicant");
      const v = c.views.banker;
      switch (parts[2]) {
        case "dispute": {
          const previous = v.dispute;
          if (v.decision !== "rejected" || (previous && !["open", "documents_requested"].includes(previous.outcome))) {
            fail(409, "A dispute requires a rejection or a request for documents.");
          }
          const note = (body.note || "").trim();
          if (!note) fail(422, "Add a note before submitting.");
          const step = !previous ? "Submitted" : previous.outcome === "documents_requested" ? "Documents supplied" : "Applicant message";
          patchCase(c, { dispute: { ...(previous || {}), note, outcome: "open",
            history: [...((previous || {}).history || []), { at: iso(), step, note }] } });
          return { outcome: "open" };
        }
        case "check": {
          if (!scored(c)) fail(409, "Wait until the explanations are complete.");
          if ((v.checks || []).length >= 5) fail(429, "All five checks for this revision have been used.");
          const grid = R.check_grid;
          const base = c.fixture + (body.correction ? "|" + body.correction : "");
          const bits = grid.bases[base] || grid.bases[c.fixture];
          const ai = Math.max(0, Math.min(grid.amounts.length - 1, Math.round(body.amount / 25000) - 1));
          const m = Math.max(6, Math.min(60, Math.round(body.months)));
          const q = Math.max(0, Math.min(3, body.income_proof ?? v.inputs.income_proof ?? 0));
          const passed = bits ? bits[(ai * 55 + (m - 6)) * 4 + q] === "1" : false;
          const view = { below_cutoff: passed, same_model: true,
            quote: quote(body.amount, body.months, (v.online || {}).offer || "personal"), correction: body.correction || null };
          patchCase(c, { checks: [...(v.checks || []), { id: hex(8), status: "complete", ...view }] });
          return view;
        }
        case "rescore": {
          const draft = verify(S, "sign", c.id, body).payload;
          delete S.challenges[body.challenge_id];
          const online = { ...copy(v.online), acceptance: null, quote: disclosure(draft.inputs, (v.online || {}).offer || "personal"),
            timeline: [...((v.online || {}).timeline || []), { step: "Signed and submitted", at: iso() }] };
          rescore(S, c, draft.inputs, online);
          return { id: c.id, revision: c.views.banker.revision };
        }
        case "consents": {
          const consent = v.online && v.online.consents[parts[3]];
          if (!consent || !consent.given) fail(404, "Consent not found.");
          if (!consent.withdrawn) {
            const online = timelineStep(v.online, "Consent withdrawn: " + parts[3]);
            online.consents = { ...online.consents, [parts[3]]: { ...consent, withdrawn: iso() } };
            patchCase(c, { online });
          }
          return { withdrawn: true };
        }
        case "accept-code":
          if (v.decision !== "approved" || !v.online || v.online.acceptance || !consentValid(v.online)) fail(409, "This offer cannot be accepted.");
          return challenge(S, "accept", c.id, v.revision);
        case "accept": {
          if (v.online && v.online.acceptance) return v.online.acceptance;
          verify(S, "accept", c.id, body);
          delete S.challenges[body.challenge_id];
          const acceptance = { at: iso(), cooling_off_ends: iso(now() + 3 * 86400000), simulated: true };
          patchCase(c, { online: { ...timelineStep(v.online, "Offer accepted"), acceptance } });
          return acceptance;
        }
        default:
      }
    }

    // ----- banker -----
    if (role === "banker") {
      if (parts[1] === "form") return copy(R.get["banker/form"]);
      if (parts[1] === "records") return copy(R.get["banker/records"]);
      if (parts[1] === "report") return copy(R.get["banker/report?refresh=0"]);
      if (parts[1] === "payments") return payments(S, parts, body, true);
      if (parts[1] === "risk-book") {
        if (parts[2]) return copy(R.get[`banker/risk-book/${parts[2]}?version=${query.get("version")}`]) || fail(404, "Not recorded in this demo.");
        const band = query.get("band") || "watch";
        const offset = Number(query.get("offset") || 0);
        const page = copy(R.get[`banker/risk-book?band=${band}&offset=${offset}`]);
        if (!page) fail(404, "Not recorded in this demo.");
        let recordedTotal = 0;
        for (const o of [0, 10, 20]) recordedTotal += (R.get[`banker/risk-book?band=${band}&offset=${o}`]?.items.length || 0);
        page.total = Math.min(page.total, recordedTotal);
        return page;
      }
      if (parts[1] === "consults") {
        const item = S.consults.find(x => x.id === parts[2]);
        if (!item) fail(404, "Consultation not found.");
        if (item.status !== "open") fail(409, "This consultation is closed.");
        const note = (body.note || "").trim();
        if (!note) fail(422, "Enter a review note.");
        Object.assign(item, { outcome: body.outcome, status: body.outcome === "follow_up" ? "open" : "closed",
          history: [...item.history, { at: iso(), step: body.outcome, note }] });
        return copy(item);
      }
      if (parts[1] === "applications") {
        const c = newCase(S, "meena", body.inputs, null, true);
        return { id: c.id, revision: 1 };
      }
      const c = getCase(S, parts[1]);
      const v = c.views.banker;
      switch (parts[2]) {
        case "details": return { applicant: caseView(c, "applicant"), banker: caseView(c, "banker") };
        case "compare": case "programs": case "risk": case "record": return part(c, parts[2]);
        case "replay": {
          const revision = Number(query.get("revision") || 1);
          const key = c.src === "corrected" && revision === v.revision ? "corrected/replay?revision=2"
            : `banker/${c.src === "corrected" ? R.corrected.source : c.src}/replay?revision=1`;
          return copy(R.get[key]);
        }
        case "decision": {
          if (body.revision !== v.revision || !scored(c) || v.decision !== null) fail(409, "This revision is no longer awaiting a decision.");
          if (body.decision === "approved" && !consentValid(v.online)) fail(409, "A required consent was withdrawn.");
          patchCase(c, { decision: body.decision, decision_note: (body.note || "").trim(),
            online: v.online ? timelineStep(v.online, "Banker " + body.decision) : v.online });
          return { decision: body.decision };
        }
        case "dispute-message": {
          const d = v.dispute;
          if (body.revision !== v.revision || !d || !["open", "documents_requested"].includes(d.outcome)) {
            fail(409, "This dispute can no longer receive replies.");
          }
          const note = (body.note || "").trim();
          if (!note) fail(422, "Add a note before submitting.");
          patchCase(c, { dispute: { ...d, history: [...(d.history || []), { at: iso(), step: "Bank message", note }] } });
          return { outcome: d.outcome };
        }
        case "review": {
          if (body.revision !== v.revision || (v.dispute || {}).outcome !== "open") fail(409, "This dispute is no longer open.");
          const note = (body.note || "").trim();
          if (!note) fail(422, "Add a note before submitting.");
          const resolved = { ...v.dispute, outcome: body.outcome, review_note: note,
            history: [...(v.dispute.history || []), { at: iso(), step: body.outcome, note }] };
          if (body.outcome === "accepted" && body.apply_correction) {
            const finding = (v.result && v.result.findings || [])[0];
            if (!finding || !consentValid(v.online)) fail(409, "No supported correction or consent remains on this revision.");
            patchCase(c, { dispute: resolved });
            const online = v.online ? timelineStep(v.online, "Evidence correction accepted") : null;
            rescore(S, c, { ...v.inputs, [finding.field]: finding.correction }, online);
            return { outcome: body.outcome, id: c.id, revision: c.views.banker.revision };
          }
          patchCase(c, { dispute: resolved });
          return { outcome: body.outcome };
        }
        case "rescore": {
          if (body.revision !== v.revision || !scored(c)) fail(409, "This revision is unavailable for rescore.");
          rescore(S, c, body.inputs, v.online ? { ...timelineStep(v.online, "Staff re-score"), acceptance: null } : null);
          return { id: c.id, revision: c.views.banker.revision };
        }
        default:
      }
    }
    fail(404, "Not available in the frontend-only demo.");
  }

  function payments(S, parts, body, banker = false) {
    if (banker) {
      const item = S.payments.find(p => p.id === parts[2]);
      if (!item) fail(404, "Payment not found.");
      const note = (body.note || "").trim();
      if (!note) fail(422, "Enter a review note.");
      if (body.action === "release" && item.status !== "confirmed") fail(409, "A payment can be released after customer confirmation.");
      if (body.action === "block" && !["held", "confirmed", "reported"].includes(item.status)) fail(409, "This payment is no longer under review.");
      const status = body.action === "release" ? "released" : "blocked";
      Object.assign(item, paymentStep({ ...item, status, note }, status));
      return paymentView(item, "banker");
    }
    if (!parts[2]) {
      const previous = S.payments.find(p => p.request_id === body.request_id);
      if (previous) return paymentView(previous, "applicant");
      if (S.payments.filter(p => ["held", "confirmed"].includes(p.status)).length >= 10) fail(429, "Resolve open payments before adding another.");
      const [amount, recipient, knownPayee, knownDevice, recent] = EXAMPLES[body.scenario];
      const signals = evaluate(amount, knownPayee, knownDevice, recent);
      const score = signals.reduce((t, s) => t + s.points, 0);
      const status = score >= THRESHOLD ? "held" : "allowed";
      const item = { id: hex(7), request_id: body.request_id, amount, recipient, status, score, signals,
        facts: { typical_amount: TYPICAL, known_payee: knownPayee, known_device: knownDevice, attempts_last_10m: recent },
        timeline: [{ at: iso(), step: status }], note: "", policy: POLICY, threshold: THRESHOLD };
      S.payments.unshift(item);
      return paymentView(item, "applicant");
    }
    const item = S.payments.find(p => p.id === parts[2]);
    if (!item) fail(404, "Payment not found.");
    if (parts[3] === "code") {
      if (item.status !== "held") fail(409, "This payment is no longer awaiting confirmation.");
      return challenge(S, "payment", item.id, null);
    }
    if (parts[3] === "confirm") {
      if (item.status !== "held") fail(409, "This payment is no longer awaiting confirmation.");
      verify(S, "payment", item.id, body);
      delete S.challenges[body.challenge_id];
      Object.assign(item, paymentStep({ ...item, status: "confirmed" }, "confirmed"));
      return paymentView(item, "applicant");
    }
    if (parts[3] === "report") {
      if (!["held", "confirmed"].includes(item.status)) fail(409, "This payment is no longer under review.");
      Object.assign(item, paymentStep({ ...item, status: "reported" }, "reported"));
      return paymentView(item, "applicant");
    }
    fail(404, "Not available in the frontend-only demo.");
  }

  // ---------- fetch shim ----------
  const respond = (status, body) => new Response(body === null || status === 204 ? null : JSON.stringify(body),
    { status, headers: { "Content-Type": "application/json" } });

  window.fetch = async (input, init = {}) => {
    const url = new URL(typeof input === "string" ? input : input.url, location.href);
    if (url.origin !== location.origin || !url.pathname.startsWith("/lan/")) return realFetch(input, init);
    R ??= await recorded;
    const method = (init.method || "GET").toUpperCase();
    let body = {};
    try { body = init.body ? JSON.parse(init.body) : {}; } catch { body = {}; }
    const S = load();
    try {
      const result = route(S, method, url.pathname.slice(5).replace(/\/$/, ""), url.searchParams, body);
      save(S);
      return respond(result === null || result === undefined ? 204 : 200, result ?? null);
    } catch (error) {
      if (!(error instanceof Fail)) { console.error(error); return respond(500, { detail: "The demo could not complete this step." }); }
      save(S);
      return respond(error.status, { detail: error.detail });
    }
  };

  window.spashtaResetDemo = () => { localStorage.removeItem(KEY); location.reload(); };

  // A small label on every screen so nobody mistakes this for the live server.
  document.addEventListener("DOMContentLoaded", () => {
    const bar = document.createElement("div");
    bar.className = "frontend-demo-bar";
    bar.innerHTML = "<span><strong>Frontend-only demo.</strong> Results were recorded from the real model on synthetic data; "
      + "changes stay in this browser.</span>";
    const reset = document.createElement("button");
    reset.type = "button";
    reset.className = "secondary";
    reset.textContent = "Reset demo";
    reset.onclick = () => window.spashtaResetDemo();
    bar.append(reset);
    document.body.append(bar);
  });
})();
