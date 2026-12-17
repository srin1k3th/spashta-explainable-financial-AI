"use strict";

const navigation = [
  ["overview", "Overview", "⌂"], ["workbench", "Decision workbench", "⌕"],
  ["applications", "Online applications", "▤"], ["consults", "Program consults", "▣"],
  ["risk", "Default risk", "△"], ["grievances", "Grievance queue", "☷"],
  ["record", "Record", "↻"], ["report", "Report card", "▥"], ["fraud", "Fraud queue", "◇"],
  ["models", "Models", "▱"], ["audit", "Bias and proxy audit", "⚖"],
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

function caseStage(item) {
  return item.decision ? statusNames[item.decision] : item.stage;
}

function showLiveChanges(previous, next, resumed) {
  const box = $("live-news");
  let activity = [];
  if (previous) {
    const cases = new Map(previous.cases.map(item => [item.id, item]));
    activity = next.cases.flatMap(item => {
      const old = cases.get(item.id);
      if (!old || old.status !== item.status || old.stage !== item.stage || old.revision !== item.revision ||
          old.decision !== item.decision || old.dispute?.outcome !== item.dispute?.outcome ||
          old.online?.acceptance?.at !== item.online?.acceptance?.at) {
        const status = item.online?.acceptance ? t("Offer accepted") :
          item.dispute?.outcome !== old?.dispute?.outcome && item.dispute ? t(statusNames[item.dispute.outcome]) : t(caseStage(item));
        return [role === "applicant" ? t(customerStatus(item)[0]) :
          t("Application") + " " + (item.reference || item.id.slice(0, 8)) + " · " + status];
      }
      return [];
    });
    const payments = new Map((previous.payments || []).map(item => [item.id, item.status]));
    for (const item of next.payments || []) {
      if (payments.get(item.id) !== item.status) {
        activity.push(t("Payment") + " " + item.id.slice(0, 8).toUpperCase() + " · " + t(paymentLabels[item.status]));
      }
    }
    if (JSON.stringify(previous.consults) !== JSON.stringify(next.consults)) activity.push(t("Program consultations updated"));
    if (previous.model_ready !== next.model_ready) activity.push(t("Credit model ready"));
  }
  if (!previous || resumed) activity.unshift(t(previous ? "Reconnected" : "Live updates connected"));
  if (activity.length) {
    const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    box.replaceChildren(el("strong", t("Live update")), el("span", activity.slice(0, 3).join("  ·  ")),
      el("time", time, "muted mono"));
    box.hidden = false;
  }
}

function stateTag(item) {
  const status = item.decision || item.status;
  const tagNode = tag(status);
  tagNode.classList.add("status-" + status);
  return tagNode;
}

function openCase(item) {
  selected = item.id;
  if (location.hash === "#workbench") banker();
  else setSection("workbench");
}

function applicationTable(items, mode = "full") {
  const summary = mode === "summary";
  return table(summary ? ["Applicant", "Amount", "Outcome", "Latest activity"] :
    ["Reference", "Profile", "Loan request", "Purpose", "Consents", "Outcome", "Status"],
  items.map(item => {
    const link = button(item.reference, () => openCase(item), true);
    link.classList.add("table-link");
    const amount = inr(item.inputs.loan_amount);
    const profile = item.online?.fixture || "Synthetic";
    const status = stateTag(item);
    if (summary) return [link, amount, status, caseStage(item)];
    const consents = wrap("div", "meta", ...Object.entries(item.online?.consents || {}).map(([key, value]) =>
      el("span", (value.given && !value.withdrawn ? "✓ " : "– ") +
        ({ bureau: "Credit record", statement: "Statement", processing: "Processing", updates: "Updates" }[key]),
      "tag " + (value.given && !value.withdrawn ? "status-approved" : ""))));
    return [link, profile, amount + " · " + item.inputs.loan_tenure_months + " mo", purposes[item.online?.purpose] || "—",
      consents, status, item.online?.acceptance ? "Offer accepted" : caseStage(item)];
  }));
}

function overview() {
  const cases = state.cases;
  const declined = cases.filter(c => c.decision === "rejected");
  const supporting = declined.filter(c => c.result?.review?.groups.some(g => g.confirmed && !g.sensitive));
  const grievances = cases.filter(c => ["open", "documents_requested"].includes(c.dispute?.outcome));
  const tiles = [
    ["Applications scored", cases.filter(c => c.result).length], ["Declined", declined.length],
    ["Declines with a supported driver", supporting.length + "/" + declined.length],
    ["Record errors that change the recommendation", cases.filter(c => c.result?.findings?.some(f => f.changes_recommendation)).length],
    ["Open grievances", grievances.length], ["Payments under review", (state.payments || []).filter(p => ["held", "confirmed", "reported"].includes(p.status)).length],
  ];
  return wrap("div", "stack", stats(tiles),
    wrap("div", "console-twocol", panel("Recent decisions", ...(cases.length ? [applicationTable(cases.slice(0, 10), "summary")] :
      [el("p", "Submitted applications appear here.", "muted")])),
    wrap("div", "stack", panel("System", stats([["Credit model", state.model_ready ? "Ready" : "Awaiting training"],
      ["Live connection", $("connection").dataset.live === "true" ? "Connected" : "Connecting"]])),
    panel("Review an application", button("Decision workbench", () => setSection("workbench"), true),
      button("Online applications", () => setSection("applications"), true)))));
}

function grievances() {
  const tickets = state.cases.filter(item => item.dispute || item.history.some(value => value.dispute));
  if (!tickets.length) return panel("Correction requests", el("p", "No grievances have been submitted.", "muted"));
  return panel("Correction requests", table(["Application", "Revision", "Status", "Applicant note", "Open"],
    tickets.flatMap(item => [...item.history, item].filter(revision => revision.dispute).map(revision =>
      [item.reference, String(revision.revision), tag(revision.dispute.outcome), revision.dispute.note,
        button("Open decision", () => openCase(item), true)]))));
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
    panel("Decision metrics", stats([["Score (log-odds)", asLogOdds.toFixed(3)], ["Cut-off", cutoff.toFixed(3)],
      ["Margin", (asLogOdds - cutoff).toFixed(3)], ["Default estimate", percent(result.probability)],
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
  document.title = title + " · Spashta";
  const nav = wrap("nav", "console-nav", el("h2", "Bank console"));
  nav.setAttribute("aria-label", "Bank console navigation");
  const groups = { overview: "Workspace", consults: "Customer support", risk: "Risk and decisions", record: "Governance" };
  const organization = ["overview", "workbench", "applications", "consults", "grievances", "risk", "fraud", "record", "report", "models", "audit"];
  for (const name of organization) {
    const [, label, glyph] = navigation.find(item => item[0] === name);
    if (groups[name]) nav.append(el("p", groups[name], "nav-group eyebrow"));
    const link = wrap("a", "", el("span", glyph, "nav-mark"), el("span", label));
    link.href = "#" + name;
    link.firstChild.setAttribute("aria-hidden", "true");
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
      panel("Credit stack", el("p", state.model_ready ? "Live scoring · 19 model inputs" : "Awaiting training"), el("p", "XGBoost, LightGBM, MLP and a logistic meta-learner", "muted")),
      panel("Logistic benchmark", el("p", "Credit model comparison")),
      panel("Offer ranker", el("p", "Eligibility and total-cost ranking")),
      panel("Payment review", el("p", "Active · Synthetic payment signals"))),
      panel("Same data, different models", button("Open model comparison report", openReport, true))),
    audit: () => wrap("div", "stack", panel("Offer steering audit", button("Open model and risk report", openReport, true)),
      panel("Restricted audit", button("Open auditor view", () => openAudit(selectedCase)))),
  }[id]();
  const descriptions = {
    overview: "Track new applications and payments that need review.",
    workbench: "Review the application, see the evidence, and record a decision.",
    applications: "Browse applications submitted by customers.",
    consults: "Follow up on requests about savings and loan options.",
    risk: "Review measured risk and calibration on synthetic data.",
    grievances: "Follow up on requests to reconsider a decision.",
    record: "Verify the event chain and replay a recorded decision.",
    report: "Review model performance and explanation checks.",
    fraud: "Review payment holds, customer confirmations and reports.",
    models: "Inspect the loan stack, the benchmark and the payment review policy.",
    audit: "Review offer steering and restricted access records.",
  };
  const header = wrap("header", "split console-heading",
    wrap("div", "", el("h1", title), el("p", descriptions[id], "muted")),
    wrap("div", "actions", tag("Synthetic data"), ...(["workbench", "overview", "applications"].includes(id) ?
      [button("New applicant", () => editBankCase())] : [])));
  if (id === "overview") header.classList.add("console-overview-heading");
  workspace.replaceChildren(wrap("div", "console-shell", nav, wrap("div", "console-content stack", header, content)));
  if (activeScreen !== id) {
    activeScreen = id;
    window.scrollTo({ top: 0 });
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

function fraudQueue() {
  const list = state.payments || [];
  if (!list.length) return panel("Payment reviews", el("p", "Simulate a payment in the customer app to add it to this queue.", "muted"));
  const active = list.find(item => item.id === selectedPayment) || list[0];
  const tableNode = table(["Payment", "Amount", "Status"], list.map(item => [
    button(item.id.slice(0, 8).toUpperCase(), () => { selectedPayment = item.id; banker(); }, true),
    inr(item.amount), paymentLabels[item.status],
  ]));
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
  return wrap("div", "console-twocol", panel("Payment reviews", tableNode),
    panel(active.recipient, el("p", paymentLabels[active.status], "tag"), stats([["Amount", inr(active.amount)],
      ["Risk points", String(active.score)], ["Review threshold", String(active.threshold)]]),
    table(["Signal", "Evidence", "Points"], active.signals.map(s => [s.name, s.detail, String(s.points)])),
    ...(active.note ? [el("p", active.note, "note")] : []),
    ...(actions.length ? [note, wrap("div", "actions", ...actions)] : []), timeline(active)));
}
