"use strict";

const navigation = [
  ["overview", "Overview"], ["workbench", "Decision workbench"],
  ["applications", "Online applications"], ["consults", "Program consults"],
  ["risk", "Default risk"], ["grievances", "Grievance queue"],
  ["record", "Record"], ["report", "Report card"], ["fraud", "Fraud queue"],
  ["models", "Models"], ["audit", "Bias and proxy audit"],
];
const paymentLabels = {
  allowed: "Allowed", held: "Payment held", confirmed: "Customer confirmed", reported: "Customer reported",
  released: "Released", blocked: "Blocked", linked_to_customer: "Linked to customer",
};
let paymentDialog;
let selectedPayment;
let activeScreen;
let recordPanel;
let recordLoading;

function setSection(name) {
  location.hash = name;
}

window.addEventListener("hashchange", () => { if (role === "banker" && authenticated) banker(); });

function bankerDecisionReady(item) {
  return item.status === "scored" && !item.decision;
}

function bankerCaseBadge(item) {
  if (item.dispute?.outcome === "open") return el("span", "Dispute open", "tag tone-attention");
  if (item.dispute?.outcome === "documents_requested") return el("span", "Waiting for documents", "tag tone-info");
  if (item.online?.acceptance) return el("span", "Offer accepted", "tag tone-good");
  if (bankerDecisionReady(item)) return el("span", "Ready for decision", "tag tone-attention");
  return tag(item.decision || item.status);
}

function bankerQueuePriority(item) {
  if (item.dispute?.outcome === "open") return 0;
  if (bankerDecisionReady(item)) return 1;
  if (item.status === "failed") return 2;
  return 3;
}

function modelCheck(result) {
  return result ? el("span", result.denied ? "Review advised" : "Below cutoff",
    "tag " + (result.denied ? "tone-attention" : "tone-info")) : "—";
}

let focusCaseOnOpen = false;

function openCase(item) {
  selected = item.id;
  focusCaseOnOpen = true;
  if (location.hash === "#workbench") banker();
  else setSection("workbench");
}

function applicationTable(items, mode = "full") {
  const summary = mode === "summary";
  return table(summary ? ["Reference", "Loan request", "Status", "Model check"] :
    ["Reference", "Profile", "Loan request", "Purpose", "Consents", "Status", "Model check"],
  items.map(item => {
    const link = button(item.reference, () => openCase(item), true);
    link.classList.add("table-link");
    const loan = inr(item.inputs.loan_amount) + " · " + item.inputs.loan_tenure_months + " mo";
    const profile = applicantName(item.online?.fixture) || "Synthetic applicant";
    if (summary) return [link, loan, bankerCaseBadge(item), modelCheck(item.result)];
    const consents = wrap("div", "meta", ...Object.entries(item.online?.consents || {}).map(([key, value]) =>
      el("span", (value.given && !value.withdrawn ? "✓ " : "– ") +
        ({ bureau: "Credit record", statement: "Statement", processing: "Processing", updates: "Updates" }[key]),
      "tag " + (value.given && !value.withdrawn ? "status-approved" : ""))));
    return [link, profile, loan, purposes[item.online?.purpose] || "—",
      consents, bankerCaseBadge(item), modelCheck(item.result)];
  }));
}

function reviewShortcut(label, total, open) {
  const control = button("", open, true);
  control.classList.add("review-shortcut");
  control.append(el("span", label), el("strong", count(total)));
  return control;
}

function overview() {
  const cases = state.cases;
  const declined = cases.filter(c => c.decision === "rejected");
  const supporting = declined.filter(c => c.result?.review?.groups.some(g => g.confirmed && !g.sensitive));
  const ready = cases.filter(bankerDecisionReady).sort((a, b) => b.updated_at - a.updated_at);
  const disputes = cases.filter(c => c.dispute?.outcome === "open").length;
  const payments = (state.payments || []).filter(p => ["held", "confirmed", "reported"].includes(p.status)).length;
  const attention = wrap("div", "review-shortcuts",
    reviewShortcut("Ready for decision", ready.length, () => {
      bankerFilter = "pending";
      bankerSearch = "";
      if (ready.length) openCase(ready[0]);
      else setSection("workbench");
    }),
    reviewShortcut("Open grievances", disputes, () => setSection("grievances")),
    reviewShortcut("Payments under review", payments, () => setSection("fraud")));
  const tiles = [
    ["Applications scored", cases.filter(c => c.result).length], ["Declined", declined.length],
    ["Declines with a supported driver", supporting.length + "/" + declined.length],
    ["Record errors that change the recommendation", cases.filter(c => c.result?.findings?.some(f => f.changes_recommendation)).length],
  ];
  return wrap("div", "stack", attention, stats(tiles),
    wrap("div", "console-twocol", panel("Recent applications", ...(cases.length ? [applicationTable(cases.slice(0, 10), "summary")] :
      [el("p", "Submitted applications appear here.", "muted")])),
    wrap("div", "stack", panel("System", stats([["Credit model", state.model_ready ? "Ready" : "Awaiting training"]])),
    panel("Review an application", button("Decision workbench", () => {
      bankerFilter = "";
      bankerSearch = "";
      setSection("workbench");
    }, true), button("Online applications", () => setSection("applications"), true)))));
}

function grievances() {
  const tickets = state.cases.filter(item => item.dispute || item.history.some(value => value.dispute));
  if (!tickets.length) return panel("Correction requests", el("p", "No grievances have been submitted.", "muted"));
  const revisions = tickets.flatMap(item => [...item.history, item].filter(revision => revision.dispute)
    .map(revision => ({ item, revision, current: revision === item })));
  const actionable = ({ revision, current }) => Number(current && revision.dispute.outcome === "open");
  revisions.sort((a, b) => actionable(b) - actionable(a));
  return panel("Correction requests", table(["Application", "Revision", "Status", "Applicant note", "Open"],
    revisions.map(({ item, revision, current }) => [
      item.reference, String(revision.revision), current ? tag(revision.dispute.outcome) :
        el("span", statusNames[revision.dispute.outcome] || revision.dispute.outcome, "tag"),
      revision.dispute.note,
      button("Open decision", () => openCase(item), true),
    ])));
}

function bankerScoreSummary(result) {
  if (!result) return [];
  const margin = pp((result.probability - result.threshold) * 100);
  const score = wrap("div", "banker-score-summary",
    wrap("div", "split banker-score-header", el("h3", "Model check"), modelCheck(result)),
    stats([["Default estimate", percent(result.probability)], ["Model cutoff", percent(result.threshold)],
      ["Difference from cutoff", margin], ["Repayment burden", percent(result.burden)]]));
  const reasons = (result.review?.groups || []).filter(group => group.confirmed && !group.sensitive);
  if (reasons.length) score.append(wrap("div", "banker-supported",
    el("strong", "Supported drivers"), wrap("ul", "", ...reasons.map(g => el("li", g.name)))));
  return [score];
}

function bankerEvidence(c, openSections) {
  const findings = c.result?.findings || [];
  if (!findings.length) return [];
  const changed = findings.filter(finding => finding.changes_recommendation).length;
  const title = findings.length + (findings.length === 1 ? " potential record error" : " potential record errors");
  const summary = changed ? changed === 1 ? "1 correction changed the model recommendation in testing." :
    changed + " corrections changed the model recommendation in testing." :
    "The model recommendation stayed the same when each correction was tested.";
  const reviewKey = c.id + ":" + c.revision + ":evidence";
  const evidence = details("Inspect source evidence", wrap("div", "stack", ...evidenceCards(findings)), openSections.has(reviewKey));
  evidence.dataset.reviewKey = reviewKey;
  return [wrap("section", "banker-evidence", el("h3", title), el("p", summary), evidence)];
}

function workbenchMetrics(result) {
  if (!result) return [];
  const score = value => Math.log(Math.max(1e-7, Math.min(1 - 1e-7, value)) / Math.max(1e-7, 1 - value));
  const asLogOdds = score(result.probability);
  const cutoff = score(result.threshold);
  const groups = result.review?.groups || [];
  const scale = Math.max(.001, ...groups.map(group => Math.abs(group.log_odds)));
  const attribution = groups.map(group => {
    const bar = el("span", undefined, "bar " + (group.log_odds > 0 ? "negative" : "positive"));
    const width = 50 * Math.abs(group.log_odds) / scale;
    bar.style.left = (group.log_odds < 0 ? 50 - width : 50) + "%";
    bar.style.width = width + "%";
    return [group.name, wrap("span", "bar-track", bar), group.log_odds.toFixed(3)];
  });
  const reasons = groups.filter(group => group.confirmed && !group.sensitive);
  return [
    panel("Decision metrics", stats([["Score (log-odds)", asLogOdds.toFixed(3)], ["Cutoff (log-odds)", cutoff.toFixed(3)],
      ["Margin (log-odds)", (asLogOdds - cutoff).toFixed(3)],
      ["Model rows", count(result.rows)], ["SHAP + LIME", duration(result.shap.elapsed_ms + result.lime.elapsed_ms)]])),
    ...(groups.length ? [wrap("div", "console-twocol",
      panel("Reasons supported by a swap test", ...(reasons.length ?
        [table(["Data source", "Risk drop (log-odds)"], reasons.map(g => [g.name, g.drop.toFixed(3)]))] :
        [el("p", "No group passed the swap test for this application.", "muted")])),
      panel("Influence by data source", table(["Source", "Influence", "Log-odds"], attribution)))] : []),
  ];
}

function loadRecords(refresh = false) {
  if (recordLoading) return recordLoading;
  if (!refresh && recordPanel) return Promise.resolve();
  recordLoading = api("banker/records").then(r => { recordPanel = r; }).finally(() => { recordLoading = null; });
  return recordLoading;
}

function records() {
  const widget = wrap("div", "stack", el("p", "Loading decision records…", "muted"));
  const paint = () => {
    const data = recordPanel;
    widget.replaceChildren(wrap("div", "actions", tag(data.chain.intact ? "Chain intact" : "Chain needs review"),
      el("span", count(data.chain.n) + " records", "muted"),
      button("Verify chain", async () => { await loadRecords(true); paint(); }, true)),
    panel("Decision and payment records", table(["#", "Time", "Event", "Reference", "Status", "Hash", "Previous", "Replay"], data.events.map(item => [
      String(item.seq), item.at ? dateTime(item.at) : "—", item.action.replaceAll("_", " "), item.ref,
      item.status || "—", el("span", item.digest.slice(0, 10), "mono"), el("span", item.previous.slice(0, 10), "mono"),
      item.replayable ? button("Replay", async () => {
        const result = await api(`banker/${item.target}/replay?revision=${item.revision}`, undefined, "POST");
        const title = result.matches ? "Matches recorded score" : "Recorded score differs";
        loanDialog(title, el("p", percent(result.probability) + " · model " + result.version.slice(0, 12)));
      }, true) : "—",
    ]))));
  };
  loadRecords().then(paint).catch(error => widget.replaceChildren(el("p", error.message, "notice")));
  return widget;
}

function renderConsole(workbench, selectedCase) {
  const view = location.hash.slice(1);
  const screen = navigation.find(([id]) => id === view) || navigation[0];
  const [id, title] = screen;
  $("title").textContent = title;
  const nav = el("nav", undefined, "console-nav");
  nav.setAttribute("aria-label", "Bank console navigation");
  for (const [name, label] of navigation) {
    const link = el("a", label);
    link.href = "#" + name;
    if (name === id) link.setAttribute("aria-current", "page");
    nav.append(link);
  }
  const content = {
    overview,
    workbench: () => workbench,
    applications: () => panel("Online applications", applicationTable(state.cases.filter(item => item.online))),
    consults: () => {
      const queue = consultationList(state.consults || [], true);
      return queue.length ? panel("Customer requests", ...queue) : panel("Customer requests", el("p", "No consultations yet.", "muted"));
    },
    risk: () => wrap("div", "stack", panel("Synthetic risk book", button("Browse risk book", openRiskBook),
      button("Calibration and risk report", openReport, true)), panel("Loan applications", applicationTable(state.cases, "summary"))),
    grievances,
    record: records,
    report: () => panel("Held-out evaluation", button("Open model and risk report", openReport)),
    fraud: fraudQueue,
    models: () => wrap("div", "stack", wrap("div", "model-grid",
      panel("Credit stack", el("p", state.model_ready ? "Ready · 19 model inputs" : "Awaiting training"), el("p", "XGBoost, LightGBM, MLP and a logistic meta-learner", "muted")),
      panel("Logistic benchmark", el("p", "Credit model comparison")),
      panel("Offer ranker", el("p", "Eligibility and total-cost ranking")),
      panel("Payment review", el("p", "Active · Synthetic payment signals"))),
      panel("Same data, different models", button("Open model comparison report", openReport, true))),
    audit: () => wrap("div", "stack", panel("Offer steering audit", button("Open model and risk report", openReport, true)),
      panel("Restricted audit", button("Open auditor view", () => openAudit(selectedCase)))),
  }[id]();
  const navOffset = workspace.querySelector(".console-nav")?.scrollLeft ?? 0;
  const heading = wrap("header", "console-heading",
    wrap("div", "console-title", el("h1", title), el("span", "Synthetic data", "tag")), $("toolbar"));
  workspace.replaceChildren(wrap("div", "console-shell", nav, wrap("div", "console-content stack", heading, content)));
  nav.scrollLeft = navOffset;
  if (activeScreen !== id) {
    const current = nav.querySelector('[aria-current="page"]');
    const tab = current.getBoundingClientRect();
    const bounds = nav.getBoundingClientRect();
    nav.scrollLeft += Math.min(0, tab.left - bounds.left) + Math.max(0, tab.right - bounds.right);
    activeScreen = id;
    window.scrollTo({ top: 0 });
  }
  if (id === "workbench" && focusCaseOnOpen) {
    focusCaseOnOpen = false;
    const heading = workbench.querySelector(":scope > .stack > .panel h2");
    if (heading) {
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
      if (window.matchMedia("(max-width:900px)").matches) heading.scrollIntoView({ block: "start" });
    }
  }
}

function timeline(item) {
  return wrap("ol", "stages", ...item.timeline.map(event =>
    wrap("li", "", el("span", dateTime(event.at), "muted"), el("span", t(paymentLabels[event.step] || event.step)))));
}

function paymentMonitor() {
  const items = state.payments || [];
  return panel("Payment activity", ...(items.length ? [table(["Reference", "Status", "Risk points"], items.slice(0, 6).map(item =>
    [item.id.slice(0, 8).toUpperCase(), paymentLabels[item.status], String(item.score)]))] :
    [el("p", "Waiting for a synthetic payment.", "muted")]));
}

function openPayments() {
  paymentDialog = loanDialog("Payments");
  paymentDialog.dialog.addEventListener("close", () => { paymentDialog = null; });
  refreshPaymentDialog();
}

function customerPayment(item) {
  const actions = [];
  if (item.status === "held") actions.push(button(t("This was me"), async () => {
    const challenge = await api(`applicant/payments/${item.id}/code`, undefined, "POST");
    const { body, dialog } = loanDialog("Confirm payment");
    confirmCode(body, challenge, requestId(), "Confirm payment", async confirmation => {
      await api(`applicant/payments/${item.id}/confirm`, confirmation);
      dialog.close();
    });
  }));
  if (["held", "confirmed"].includes(item.status)) actions.push(button(t("I don’t recognise this"), async () => {
    const confirmation = loanDialog("Report this payment", el("p", t("Send this payment to the banker for review.")));
    confirmation.body.append(button(t("Report payment"), async () => {
      await api(`applicant/payments/${item.id}/report`, undefined, "POST");
      confirmation.dialog.close();
    }));
  }, true));
  return panel(inr(item.amount) + " · " + item.recipient,
    el("p", t(paymentLabels[item.status]), "tag"),
    ...(item.status === "held" ? [el("p", t("We paused this payment while we check it."), "muted")] : []),
    ...(["released", "blocked"].includes(item.status) && item.note ? [el("p", item.note, "note")] : []),
    wrap("div", "actions", ...actions), details(t("History"), timeline(item)));
}

function refreshPaymentDialog() {
  if (!paymentDialog?.dialog.open || !state) return;
  const demo = [
    ["routine", "Simulate a routine payment"], ["new_payee", "Simulate a new-recipient payment"],
    ["unusual_activity", "Simulate unusual activity"],
  ];
  paymentDialog.body.replaceChildren(el("p", t("Synthetic payments only"), "muted"),
    wrap("div", "actions", ...demo.map(([scenario, label]) =>
      button(t(label), () => api("applicant/payments", { scenario, request_id: requestId() }), true))),
    ...(state.payments || []).map(customerPayment));
}

function paymentStatusBadge(item) {
  const tone = { reported: "bad", blocked: "bad", held: "attention", confirmed: "info", released: "good", allowed: "good" }[item.status];
  return el("span", paymentLabels[item.status], "tag" + (tone ? " tone-" + tone : ""));
}

function fraudQueue() {
  const priority = { reported: 0, confirmed: 1, held: 2 };
  const list = [...(state.payments || [])].sort((a, b) => (priority[a.status] ?? 3) - (priority[b.status] ?? 3));
  if (!list.length) return panel("Payment reviews", el("p", "Simulate a payment in the customer app to add it to this queue.", "muted"));
  const active = list.find(item => item.id === selectedPayment) || list[0];
  const tableNode = table(["Payment", "Amount", "Status"], list.map(item => {
    const control = button(item.id.slice(0, 8).toUpperCase(), () => { selectedPayment = item.id; banker(); }, true);
    control.classList.add("table-link");
    control.setAttribute("aria-pressed", item.id === active.id);
    return [control, inr(item.amount), paymentStatusBadge(item)];
  }));
  const actions = [];
  const [note, value] = noteControl(active.id, "Review note for the customer");
  for (const [action, label, allowed] of [
    ["release", "Release payment", active.status === "confirmed"],
    ["block", "Block payment", ["held", "confirmed", "reported"].includes(active.status)],
  ]) {
    if (allowed) actions.push(button(label, async () => {
      await api(`banker/payments/${active.id}/review`, { action, note: value() });
      noteDrafts.delete(active.id);
    }, action === "block"));
  }
  const next = {
    held: "Waiting for the customer to confirm or report this payment.",
    confirmed: "The customer confirmed this payment. Review the risk signals before releasing it.",
    reported: "The customer reported this payment as unfamiliar.",
  }[active.status];
  return wrap("div", "console-twocol banker-fraud", panel("Payment reviews", tableNode),
    panel(active.recipient,
      wrap("div", "banker-payment-status", paymentStatusBadge(active), ...(next ? [el("p", next)] : [])),
      stats([["Amount", inr(active.amount)], ["Risk points", String(active.score)], ["Review threshold", String(active.threshold)]]),
      table(["Signal", "Evidence", "Points"], active.signals.map(signal => [
        signal.name, signal.detail, signal.points > 0 ? el("span", "+" + signal.points, "tag tone-attention") : "0",
      ])),
      ...(active.note ? [el("p", active.note, "note")] : []),
      ...(actions.length ? [wrap("section", "decision-actions stack", el("h3", "Payment decision"),
        note, wrap("div", "actions", ...actions))] : []),
      details("Payment history", timeline(active))));
}
