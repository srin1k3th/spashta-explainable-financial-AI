"use strict";

const role = location.pathname.split("/").filter(Boolean)[0];
const titles = {
  monitor: ["AI Control Centre", "Model operations"],
  applicant: ["Applicant profile", "Customer app"],
  banker: ["Loan review", "Banker console"],
};
let language = role === "applicant" && localStorage.getItem("spashta-language") === "ta" ? "ta" : "en";
const t = (value) => language === "ta" ? tamil[value] || value : value;
const $ = (id) => document.getElementById(id);
const workspace = $("workspace");
const labels = {
  credit_vintage_months: "Credit history (months)", max_dpd_12m: "Maximum days overdue in the last 12 months",
  active_loans: "Active loans", card_utilisation_pct: "Card utilisation (%)", enquiries_6m: "Credit enquiries in six months",
  occupation: "Occupation code", monthly_income: "Monthly income (₹)", income_proof: "Income proof code",
  work_tenure_months: "Work tenure (months)", avg_monthly_balance: "Average monthly balance (₹)",
  emi_bounces_6m: "Missed instalments in six months", income_regularity: "Income regularity (0–1)",
  months_with_lender: "Months with lender", loan_amount: "Requested loan amount (₹)",
  loan_tenure_months: "Repayment term (months)", age: "Age", city_tier: "City tier", region_cluster: "Region cluster",
};
const statusNames = { queued: "Queued", scoring: "Scoring", scored: "Scored", failed: "Failed",
  approved: "Approved", rejected: "Rejected", accepted: "Accepted", dismissed: "Dismissed",
  documents_requested: "Documents requested", open: "Awaiting review", ready: "Ready", running: "Training", idle: "Awaiting training" };
const percent = (n) => (n * 100).toFixed(2) + "%";
const pp = (n) => (n > 0 ? "+" : "") + n.toFixed(2) + " pp";
const duration = (ms) => ms >= 1000 ? (ms / 1000).toFixed(2) + " s" : ms.toFixed(1) + " ms";
const count = (n) => n.toLocaleString("en-IN");
let state, pollTimer, formDefinition, selected, editor, form, applications, trainButton;
let retry = 500;
let authenticated = false;
let retryTimer;
const noteDrafts = new Map();

function el(tag, text, classes) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (classes) node.className = classes;
  return node;
}

function wrap(tag, classes, ...children) {
  const node = el(tag, undefined, classes);
  node.append(...children);
  return node;
}

function button(text, action, secondary = false) {
  const node = el("button", text, secondary ? "secondary" : "");
  node.type = "button";
  node.onclick = () => perform(action, node);
  return node;
}

function setNotice(text) {
  $("notice").textContent = t(text);
  $("notice").hidden = !text;
}

async function perform(action, control) {
  control.disabled = true;
  const inline = control.closest("dialog")?.querySelector("[data-dialog-error]");
  if (inline) inline.hidden = true;
  else setNotice("");
  try {
    await action();
  } catch (error) {
    if (inline) { inline.textContent = t(error.message); inline.hidden = false; }
    else setNotice(error.message);
  } finally {
    control.disabled = false;
  }
}

async function api(path, body, method = body === undefined ? "GET" : "POST") {
  const res = await fetch("/lan/" + path, {
    method, headers: body === undefined ? {} : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({}));
    const failure = new Error(typeof error.detail === "string" ? error.detail :
      Array.isArray(error.detail) ? "Check that all required fields and notes are filled in." : "Could not complete the request.");
    failure.status = res.status;
    if (res.status === 401 && authenticated && path.startsWith(role + "/")) showSignIn();
    throw failure;
  }
  return res.status === 204 ? undefined : res.json();
}

function showSignIn() {
  authenticated = false;
  clearTimeout(retryTimer);
  clearTimeout(pollTimer);
  state = null;
  form = null;
  formDefinition = null;
  selected = null;
  if (role === "applicant") renderApplicantIdentity();
  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
  workspace.hidden = true;
  $("toolbar").hidden = true;
  $("sign-in").hidden = false;
  signInForm(role, connect, $("login-content"));
  document.body.classList.remove("signed-in");
}

async function connect() {
  try {
    const initial = await api(role + "/state");
    authenticated = true;
    if (role === "applicant" && !formDefinition) {
      draftFixture = "meena";
      formDefinition = await api("applicant/form?fixture=" + draftFixture);
    }
    $("sign-in").hidden = true;
    document.body.classList.add("signed-in");
    $("toolbar").hidden = false;
    workspace.hidden = false;
    userToolbar();
    if (role !== "monitor") trackActivity();
    render(initial);
    schedulePoll();
  } catch (error) {
    if (error.status === 401) showSignIn();
    else scheduleReconnect();
  }
}

// No WebSockets in this build: each screen asks the server for its current state every few seconds,
// and sooner while a score or a training run is in progress.
function busy() {
  if (!state) return false;
  return (state.cases || []).some(item => item.status === "queued" || item.status === "scoring")
    || (state.training && state.training.state === "running");
}

function schedulePoll(delay) {
  clearTimeout(pollTimer);
  pollTimer = setTimeout(poll, delay ?? (busy() ? 1000 : document.hidden ? 10000 : 2500));
}

async function poll() {
  if (!authenticated) return;
  try {
    render(await api(role + "/state"));
    retry = 500;
    schedulePoll();
  } catch (error) {
    if (error.status === 401) return;
    schedulePoll(retry);
    retry = Math.min(retry * 2, 8000);
  }
}

document.addEventListener("visibilitychange", () => { if (!document.hidden && authenticated) schedulePoll(0); });

function scheduleReconnect() {
  if (!authenticated && !$("sign-in").hidden) return;
  retryTimer = setTimeout(connect, retry);
  retry = Math.min(retry * 2, 8000);
}

function render(next) {
  if (JSON.stringify(state) === JSON.stringify(next)) return;
  state = next;
  if (role === "monitor") monitor();
  if (role === "applicant") applicant();
  if (role === "banker") banker();
  refreshPaymentDialog();
}

function panel(title, ...children) {
  return wrap("section", "panel", el("h2", title), ...children);
}

function stats(values) {
  return wrap("div", "stats", ...values.map(([name, value]) =>
    wrap("div", "stat", el("span", name), el("strong", value))));
}

function tag(value) {
  const stateTone = {
    approved: "good", ready: "good", accepted: "good", rejected: "bad", failed: "bad", dismissed: "bad",
    queued: "attention", running: "attention", documents_requested: "attention", open: "attention",
    scoring: "info", scored: "info",
  };
  const tone = stateTone[value];
  return el("span", t(statusNames[value] || value), "tag" + (tone ? " tone-" + tone : ""));
}

function table(headings, rows) {
  const tableNode = el("table");
  const header = wrap("tr", "", ...headings.map(t => el("th", t)));
  const cells = rows.map(row => wrap("tr", "", ...row.map(cell =>
    cell instanceof Node ? wrap("td", "", cell) : el("td", cell))));
  tableNode.append(wrap("thead", "", header), wrap("tbody", "", ...cells));
  return wrap("div", "scroll", tableNode);
}

function details(title, child, open = false) {
  const node = wrap("details", "", el("summary", title), child);
  node.open = open;
  return node;
}

function contributionTable(terms, condition = false) {
  const scale = Math.max(.01, ...terms.map(term => Math.abs(term.pp)));
  const headings = condition ? ["Feature", "Local condition", "Impact", "Weight"] : ["Feature", "Impact", "Contribution"];
  return table(headings, terms.map(term => {
    const bar = el("span", undefined, "bar " + (term.pp < 0 ? "positive" : "negative"));
    const width = 50 * Math.abs(term.pp) / scale;
    bar.style.left = (term.pp < 0 ? 50 - width : 50) + "%";
    bar.style.width = width + "%";
    const name = (labels[term.field] || term.field) + (term.sensitive ? " · restricted" : "");
    return [name, ...(condition ? [term.condition] : []), wrap("span", "bar-track", bar), pp(term.pp)];
  }));
}

function shapPanel(shap, showSummary = false) {
  return panel("KernelSHAP", stats([
    ...(showSummary ? [["Reference probability", percent(shap.baseline)], ["Runtime", duration(shap.elapsed_ms)]] : []),
    ["Background rows", count(shap.background_rows)], ["Sampled coalitions", count(shap.coalitions)], ["Model rows", count(shap.rows)],
  ]), contributionTable(shap.terms.slice(0, 6)), details("All SHAP contributions", contributionTable(shap.terms)));
}

function explanations(result) {
  if (!result) return [];
  const { shap, lime, agreement } = result;
  const rankRows = [...new Set([...agreement.shap, ...agreement.lime])].map(field => [
    labels[field], agreement.shap.includes(field) ? String(agreement.shap.indexOf(field) + 1) : "—",
    agreement.lime.includes(field) ? String(agreement.lime.indexOf(field) + 1) : "—",
  ]);
  return [
    panel("Ensemble score", stats([
      ["Default probability", percent(result.probability)], ["Decision cutoff", percent(result.threshold)],
      ["Repayment burden", percent(result.burden)], ["Total model rows", count(result.rows)],
    ]), stats([["SHAP baseline", percent(shap.baseline)], ["SHAP runtime", duration(shap.elapsed_ms)],
      ["LIME estimate", percent(lime.approximation)], ["LIME error", pp(lime.error_pp)], ["LIME runtime", duration(lime.elapsed_ms)],
    ]), el("p", "Model " + result.version.slice(0, 12), "mono muted")),
    shapPanel(shap),
    panel("LIME", stats([
      ["Weighted R²", lime.r2.toFixed(3)], ["Perturbations", count(lime.perturbations)], ["Model rows", count(lime.rows)],
    ]), contributionTable(lime.terms.slice(0, 6), true),
    details("All LIME contributions", contributionTable(lime.terms, true))),
    panel("Top-feature agreement", el("p", `${agreement.shared.length} of ${agreement.k} features in both top lists`),
      table(["Feature", "SHAP rank", "LIME rank"], rankRows)),
  ];
}

function monitor() {
  const { training, connections } = state;
  if (!trainButton) {
    trainButton = button("Train ensemble", async () => {
      await api("monitor/train", undefined, "POST");
    });
    $("toolbar").append(trainButton);
  }
  trainButton.disabled = training.state === "running";
  const report = training.report;
  const stageList = wrap("ol", "stages", ...training.stages.map(stage => {
    const extra = Object.entries(stage.metrics).map(([key, value]) =>
      ({ train_n: "training rows", folds: "folds", test_n: "held-out rows", calibration_n: "calibration rows",
        export_max_error: "max export delta" }[key] + " " + (value < 1 ? value.toExponential(2) : count(value)))).join(" · ");
    return wrap("li", "", el("span", "+" + duration(stage.elapsed_ms), "mono muted"),
      wrap("div", "", el("span", stage.name), ...(extra ? [el("div", extra, "muted mono")] : [])));
  }));
  const model = panel("Ensemble training",
    wrap("p", "meta", tag(training.state), state.model_ready ? "A model is available" : "Waiting for first model"),
    el("p", "XGBoost, LightGBM, MLP and logistic meta-learner. 19 model inputs.", "muted"),
    ...(report ? [stats([
      ["Training rows", count(report.train_n)], ["Test ROC AUC", report.models.stack.auc.toFixed(4)],
      ["ONNX max delta", report.export_max_error.toExponential(2)], ["Run time", training.elapsed_ms ? duration(training.elapsed_ms) : "Saved run"],
    ]), el("p", report.sha256.slice(0, 12), "mono muted")] : []),
    ...(training.error ? [el("p", training.error, "negative")] : []), stageList);
  const peers = panel("Connected screens", stats(Object.entries(connections).map(([key, value]) => [key, count(value)])));
  const ordered = [...state.cases].sort((a, b) => b.updated_at - a.updated_at);
  const queue = panel("Scoring activity", ...(ordered.length ? ordered.slice(0, 8).map(c => button(
    `${c.id.slice(0, 8)} / r${c.revision} · ${c.stage}`, () => { selected = c.id; monitor(); }, true)) :
    [el("p", "Waiting for a synthetic loan application.", "muted")]));
  const selectedCase = ordered.find(c => c.id === selected) || ordered[0];
  workspace.replaceChildren(wrap("div", "workspace-grid monitor-grid", wrap("div", "stack", model, peers, queue, paymentMonitor()),
    wrap("div", "stack", ...(selectedCase ? [
      panel("Application " + selectedCase.id.slice(0, 8), el("p", `Revision ${selectedCase.revision} · ${selectedCase.stage}`)),
      ...(selectedCase.partial_shap ? [shapPanel(selectedCase.partial_shap, true)] : explanations(selectedCase.result)),
    ] : [panel("Explanation diagnostics", el("p", "SHAP and LIME results appear after a score finishes.", "muted"))]))));
}

function requestId() {
  // getRandomValues also works from an HTTP LAN address.
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, "0")).join("");
}

function noteControl(key, placeholder) {
  const input = el("textarea");
  Object.assign(input, { maxLength: 1000, rows: 3, required: true, value: noteDrafts.get(key) || "" });
  input.oninput = () => noteDrafts.set(key, input.value);
  return [wrap("label", "", t(placeholder), input), () => {
    if (!input.reportValidity() || !input.value.trim()) throw new Error(t("Enter a note."));
    return input.value.trim();
  }];
}

function disputeDetails(dispute, composer = null, viewer = role) {
  if (!dispute) return [];
  const entries = dispute.history?.length ? dispute.history : [
    ...(dispute.note ? [{ step: "Submitted", note: dispute.note }] : []),
    ...(dispute.review_note ? [{ step: dispute.outcome, note: dispute.review_note }] : []),
  ];
  const applicantSteps = ["Submitted", "Documents supplied", "Applicant message"];
  const statusSteps = { documents_requested: "Documents requested", accepted: "Dispute accepted", dismissed: "Dispute dismissed" };
  const messages = entries.map(item => {
    const fromApplicant = applicantSteps.includes(item.step);
    const own = fromApplicant === (viewer === "applicant");
    return wrap("li", "dispute-message" + (own ? " own-message" : ""),
      wrap("div", "meta", el("strong", t(own ? "You" : fromApplicant ? "Applicant" : "Bank")),
        ...(item.at ? [Object.assign(el("time", dateTime(item.at), "muted"), { dateTime: item.at })] : [])),
      ...(statusSteps[item.step] ? [el("p", t(statusSteps[item.step]), "dispute-event")] : []),
      el("p", item.note, "note"));
  });
  const thread = messages.length ? wrap("ol", "dispute-messages", ...messages) :
    el("p", t("No messages in this conversation."), "muted");
  return [wrap("section", "dispute-thread", wrap("div", "split", el("h3", t("Dispute conversation")), tag(dispute.outcome)),
    thread, ...(composer ? [composer] : []))];
}

function history(entries) {
  return entries.length ? [details(t("Previous revisions"), wrap("div", "stack", ...entries.slice().reverse().map(entry =>
    wrap("div", "case", wrap("div", "meta", el("strong", t("Revision") + " " + entry.revision), tag(entry.decision || entry.status)),
      ...disputeDetails(entry.dispute)))))] : [];
}

function banker() {
  const c = state.cases.find(c => c.id === selected) || [...state.cases].sort(
    (a, b) => bankerQueuePriority(a) - bankerQueuePriority(b) || b.updated_at - a.updated_at)[0];
  if (c && location.hash === "#workbench") selected = c.id;
  const openSections = new Set(Array.from(workspace.querySelectorAll("details[open][data-review-key]"),
    node => node.dataset.reviewKey));
  const diagnosticsKey = c?.id + ":" + c?.revision + ":diagnostics";
  const decision = [];
  if (c && bankerDecisionReady(c)) {
    const [label] = noteControl(c.id + "/decision", "Optional decision note");
    const input = label.querySelector("textarea");
    input.required = false;
    decision.push(details("Add decision note", label, Boolean(input.value)),
      wrap("div", "actions", ...[["Approve", "approved"], ["Reject", "rejected"]].map(([label, decision]) =>
        button(label, async () => {
          await api(`banker/${c.id}/decision`, { decision, revision: c.revision, note: input.value });
          noteDrafts.delete(c.id + "/decision");
        }, true))));
  }
  const actions = [];
  if (["open", "documents_requested"].includes(c?.dispute?.outcome)) {
    const key = c.id + "/review";
    const [label, value] = noteControl(key, "Write a reply");
    const choices = [
      ["Accept dispute", "accepted", false], ["Ask for documents", "documents_requested", false],
      ["Dismiss dispute", "dismissed", false],
      ...(c.result?.findings?.length ? [["Accept correction and rescore", "accepted", true]] : []),
    ];
    actions.push(label, wrap("div", "actions", button("Send reply", async () => {
      await api(`banker/${c.id}/dispute-message`, { revision: c.revision, note: value() });
      noteDrafts.delete(key);
    }), ...(c.dispute.outcome === "open" ? choices : []).map(([label, outcome, apply_correction]) =>
      button(label, async () => {
        await api(`banker/${c.id}/review`, { outcome, note: value(), revision: c.revision, apply_correction });
        noteDrafts.delete(key);
      }, outcome !== "accepted"))));
  }
  const workbench = [];
  if (c) {
    if (["scored", "failed"].includes(c.status) && !c.online?.acceptance &&
        !["open", "documents_requested"].includes(c.dispute?.outcome)) {
      workbench.push(button("Edit and rescore", () => editBankCase(c), true));
    }
    workbench.push(button("Applicant preview", async () => {
      const views = await api(`banker/${c.id}/details`);
      loanDialog("Applicant preview", applicationCard(views.applicant, new Set(), true));
    }, true));
    if (c.result) {
      workbench.push(button("Default risk", async () => {
        const modal = loanDialog("Default risk", el("p", "Testing swaps against low-risk reference records…", "muted"));
        try { modal.body.replaceChildren(riskPanel(await api(`banker/${c.id}/risk`))); }
        catch (error) { modal.body.replaceChildren(el("p", error.message, "notice")); }
      }, true), button("Model comparison", async () => {
        const result = await api(`banker/${c.id}/compare`);
        loanDialog("Model comparison", el("p", result.agree ? "Both models recommend the same outcome on identical inputs." :
          "The models differ on identical inputs. The credit stack supplies the live recommendation.", "muted"),
        table(["Model", "Version", "Default estimate", "Cutoff"], [result.stack, result.challenger].map(model =>
          [model.name, model.version.slice(0, 12), percent(model.probability), percent(model.cutoff)])));
      }, true), button("Decision record", () => caseRecord(c), true));
    }
    workbench.push(button("Program fit", async () => {
      const result = await api(`banker/${c.id}/programs`);
      loanDialog("Program fit", ...result.items.map(program => programCard(program, [], true)));
    }, true));
  }
  const name = caseApplicantName(c);
  const diagnostics = c?.result ? details("SHAP and LIME diagnostics", wrap("div", "stack", ...explanations(c.result)),
    openSections.has(diagnosticsKey)) : null;
  if (diagnostics) diagnostics.dataset.reviewKey = diagnosticsKey;
  renderConsole(wrap("div", "workspace-grid", bankerQueue(c),
    wrap("div", "stack", ...(c ? [
      wrap("section", "panel banker-case-review",
        wrap("div", "split banker-case-title",
          el("h2", name || "Application " + c.reference), bankerCaseBadge(c)),
        wrap("div", "meta banker-revision muted", ...(name ? [el("span", c.reference, "mono")] : []),
          el("span", `Revision ${c.revision} · ${c.stage}`),
          ...(c.decision && (c.online?.acceptance || ["open", "documents_requested"].includes(c.dispute?.outcome)) ?
            [wrap("span", "meta", "Bank decision", tag(c.decision))] : [])),
        ...(c.decision_note ? [el("p", c.decision_note, "banker-decision-note note")] : []),
        stats([["Loan amount", inr(c.inputs.loan_amount)], ["Repayment term", c.inputs.loan_tenure_months + " months"],
          ["Monthly income", inr(c.inputs.monthly_income)]]),
        ...bankerScoreSummary(c.result),
        ...bankerEvidence(c, openSections),
        ...(decision.length ? [wrap("section", "decision-actions stack", el("h3", "Bank decision"), ...decision)] : []),
        ...disputeDetails(c.dispute, actions.length ? wrap("div", "dispute-composer stack", ...actions) : null),
        wrap("div", "actions workbench-tools", ...workbench)),
      panel("Application details", details("Submitted inputs", table(["Field", "Value"], Object.entries(c.inputs).map(([key, value]) => [
        labels[key], count(value),
      ]))), ...onlineDetails(c, true), ...showFindings(c), ...history(c.history)),
      ...workbenchMetrics(c.result), ...(diagnostics ? [wrap("section", "panel banker-diagnostics", diagnostics)] : []),
    ] : [panel("Review workspace", el("p", "Open an application to inspect its score and take action.", "muted"))]))), c);
}

function renderApplicantIdentity() {
  const name = authenticated ? caseApplicantName(state) || t("Applicant") : "";
  $("title").textContent = name || t("Applicant profile");
  document.title = $("title").textContent + " · Spashta";
  const avatar = $("profile-avatar");
  avatar.textContent = name.slice(0, 1);
  avatar.hidden = !name;
}

function translatePage() {
  document.documentElement.lang = language;
  document.title = t(titles[role][0]) + " · Spashta";
  $("role-name").textContent = t(titles[role][1]);
  $("role-context").hidden = role === "applicant";
  $("role-context").textContent = "Spashta LAN demo";
  $("title").textContent = t(titles[role][0]);
  if (role === "applicant") renderApplicantIdentity();
  $("sign-in-title").textContent = t("Sign in");
  if (!$("sign-in").hidden) signInForm(role, connect, $("login-content"));
  const switcher = $("language");
  switcher.textContent = language === "ta" ? "English" : "தமிழ்";
  switcher.lang = language === "ta" ? "en" : "ta";
  switcher.hidden = role !== "applicant";
}

document.body.dataset.role = role;
if (role === "applicant") {
  const toolbar = $("toolbar");
  const controls = wrap("div", "customer-header-controls", $("language"));
  toolbar.before(controls);
  controls.append(toolbar);
}
translatePage();
$("language").onclick = () => {
  language = language === "ta" ? "en" : "ta";
  localStorage.setItem("spashta-language", language);
  translatePage();
  translateEditor();
  if (authenticated) userToolbar();
  if (form) { refreshQuote(); applicant(); }
};
window.addEventListener("DOMContentLoaded", connect, { once: true });
