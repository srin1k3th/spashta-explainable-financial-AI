"use strict";

const role = location.pathname.slice(1);
const titles = {
  monitor: ["AI Control Centre", "Model operations"],
  applicant: ["Loan application", "Synthetic applicant"],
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
let state, socket, formDefinition, selected, editor, form, applications, trainButton;
let retry = 500;
let authenticated = false;
let retryTimer;
let previousLiveState;
let recovering = false;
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

function connection(text, live = false) {
  $("connection").dataset.label = text;
  $("connection").textContent = t(text);
  $("connection").dataset.live = live;
}

function showSignIn() {
  authenticated = false;
  clearTimeout(retryTimer);
  if (socket) {
    socket.onclose = null;
    socket.close();
    socket = null;
  }
  state = null;
  previousLiveState = null;
  recovering = false;
  form = null;
  formDefinition = null;
  selected = null;
  $("live-news").hidden = true;
  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
  workspace.hidden = true;
  $("toolbar").hidden = true;
  $("sign-in").hidden = false;
  signInForm(role, connect, $("login-content"));
  document.body.classList.remove("signed-in");
  connection("Sign-in required");
}

async function connect() {
  try {
    const initial = await api(role + "/state");
    authenticated = true;
    if (role === "applicant" && !formDefinition) {
      formDefinition = await api("applicant/form");
    }
    $("sign-in").hidden = true;
    document.body.classList.add("signed-in");
    $("toolbar").hidden = false;
    workspace.hidden = false;
    userToolbar();
    if (role !== "monitor") trackActivity();
    render(initial);
    connection("Connecting");
    socket = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws/" + role);
    socket.onmessage = ({ data }) => {
      const next = JSON.parse(data);
      showLiveChanges(previousLiveState, next, recovering);
      previousLiveState = next;
      recovering = false;
      retry = 500;
      connection("Live", true);
      render(next);
    };
    socket.onclose = scheduleReconnect;
  } catch (error) {
    if (error.status === 401) showSignIn();
    else scheduleReconnect();
  }
}

function scheduleReconnect() {
  if (!authenticated && !$("sign-in").hidden) return;
  recovering = true;
  connection("Reconnecting");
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
  return el("span", t(statusNames[value] || value), "tag");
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
  workspace.replaceChildren(wrap("div", "workspace-grid", wrap("div", "stack", peers, model, queue, paymentMonitor()),
    wrap("div", "stack", ...(selectedCase ? [
      panel("Application " + selectedCase.id.slice(0, 8), el("p", `Revision ${selectedCase.revision} · ${selectedCase.stage}`)),
      ...(selectedCase.partial_shap ? [shapPanel(selectedCase.partial_shap, true)] : explanations(selectedCase.result)),
    ] : [panel("Explanation diagnostics", el("p", "SHAP and LIME results appear after a score finishes.", "muted"))]))));
}

function requestId() {
  // getRandomValues also works from an HTTP LAN address.
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, "0")).join("");
}

function initApplicant() {
  const fields = el("div", undefined, "fields");
  for (const field of formDefinition.fields) {
    const control = el("input");
    Object.assign(control, { type: "number", name: field.key, min: field.min, max: field.max,
      step: field.integer || field.key === "loan_amount" ? 1 : "any", required: true,
      readOnly: formDefinition.locked.includes(field.key) });
    if (["occupation", "income_proof", "city_tier", "region_cluster"].includes(field.key)) {
      control.title = `Synthetic data code, ${field.min}–${field.max}`;
    }
    const name = el("span", t(labels[field.key]));
    name.dataset.label = labels[field.key];
    fields.append(wrap("label", "", name, control));
  }
  const send = el("button", "Submit application");
  send.type = "submit";
  const reset = button(t("Load synthetic example"), () => fillForm(formDefinition.example), true);
  reset.id = "load-example";
  const quote = el("section", undefined, "inline-quote");
  quote.id = "quote-live";
  quote.setAttribute("aria-live", "polite");
  form = wrap("form", "", formSelection(), fields, quote, productOptions(), wrap("div", "actions", send, reset));
  form.addEventListener("input", (event) => {
    if (["loan_amount", "loan_tenure_months"].includes(event.target.name)) refreshQuote();
  });
  editor = panel(t("Application details"), el("p", t("Enter a synthetic profile or load an example. Repayment burden is calculated from your application."), "muted"), form);
  applications = panel("Your applications");
  workspace.replaceChildren(wrap("div", "workspace-grid", editor, applications));
  fillForm(formDefinition.example);
  form.onsubmit = event => {
    event.preventDefault();
    perform(reviewSubmission, send).then(updateSubmit);
  };
}

function fillForm(values, existing, fixture = "meena") {
  draftFixture = existing?.online?.fixture || fixture;
  form.dataset.case = existing?.id || "";
  form.dataset.revision = existing?.revision || "";
  form.elements.fixture.value = draftFixture;
  form.elements.fixture.disabled = Boolean(existing);
  form.elements.purpose.value = existing?.online?.purpose || "other";
  form.elements.gold_value.value = existing?.online?.gold_value || 0;
  form.elements.willing_to_pledge.checked = existing?.online?.willing_to_pledge || false;
  selectedProduct = existing?.online?.offer || "personal";
  for (const [field, value] of Object.entries(values)) form.elements.namedItem(field).value = value;
  translateEditor();
  refreshQuote();
  editor.scrollIntoView({ block: "nearest" });
}

function translateEditor() {
  if (!form) return;
  const caseId = form.dataset.case;
  form.querySelector("button[type=submit], button:not([type])").textContent = t(caseId ? "Run rescore" : "Submit application");
  editor.querySelector("h2").textContent = caseId ? t("Edit application") + " " + caseId.slice(0, 8) : t("Application details");
  editor.querySelector("p").textContent = t("Enter a synthetic profile or load an example. Repayment burden is calculated from your application.");
  $("load-example").textContent = t("Load synthetic example");
  for (const label of form.querySelectorAll("[data-label]")) label.textContent = t(label.dataset.label);
}

function updateSubmit() {
  if (form) form.querySelector("button[type=submit], button:not([type])").disabled = !state.model_ready;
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

function disputeDetails(dispute) {
  if (!dispute) return [];
  return [wrap("div", "", wrap("div", "meta", el("strong", t("Dispute")), tag(dispute.outcome)),
    el("p", dispute.note, "note"), ...(dispute.review_note ? [el("p", dispute.review_note, "note muted")] : []),
    ...(dispute.history?.length ? [details(t("History"), wrap("ul", "", ...dispute.history.map(item =>
      el("li", dateTime(item.at) + " · " + t(item.step) + " · " + item.note))))] : []))];
}

function history(entries) {
  return entries.length ? [details(t("Previous revisions"), wrap("div", "stack", ...entries.slice().reverse().map(entry =>
    wrap("div", "case", wrap("div", "meta", el("strong", t("Revision") + " " + entry.revision), tag(entry.decision || entry.status)),
      ...disputeDetails(entry.dispute)))))] : [];
}

function applicant() {
  if (!form) initApplicant();
  updateSubmit();
  const cases = state.cases.map(c => {
    const canRescore = ["scored", "failed"].includes(c.status) &&
      !["open", "documents_requested"].includes(c.dispute?.outcome) && !c.online?.acceptance;
    const actions = [];
    if (canRescore) {
      actions.push(button(t("Edit and rescore"), () => fillForm(c.inputs, c), true));
    }
    if (c.result) actions.push(button(t("What-if check"), () => whatIf(c), true));
    if (c.result?.findings?.length) {
      const pdf = el("a", t("Download correction draft"));
      pdf.href = `/lan/applicant/${c.id}/packet.pdf`;
      pdf.download = "";
      actions.push(details(t("Evidence to review"), wrap("div", "stack", ...evidenceCards(c.result.findings), pdf)));
    }
    if (c.decision === "rejected" && (!c.dispute || c.dispute.outcome === "documents_requested")) {
      const key = c.id + "/dispute";
      const [label, value] = noteControl(key, "What should the banker review?");
      actions.push(details(t(c.dispute ? "Reply with documents" : "Dispute this decision"), wrap("div", "stack", label, button(t("Send dispute"), async () => {
        await api(`applicant/${c.id}/dispute`, { note: value() });
        noteDrafts.delete(key);
      })), noteDrafts.has(key)));
    }
    return wrap("article", "case", wrap("div", "meta", el("strong", c.reference), tag(c.decision || c.status)),
      el("p", t("Revision") + " " + c.revision + " · " + t(c.stage), "muted"),
      ...(c.result ? previewApplicantResult(c) : []),
      ...(c.decision_note ? [el("p", c.decision_note, "note muted")] : []),
      ...disputeDetails(c.dispute), ...actions, ...onlineDetails(c), ...history(c.history));
  });
  applications.replaceChildren(el("h2", t("Your applications")),
    ...(!state.model_ready ? [el("p", t("Waiting for the operator to train the model."), "muted")] : []),
    ...(cases.length ? cases : [el("p", t("Submitted applications appear here."), "muted")]),
    ...consultationList(state.consults || [], false));
}

function banker() {
  const c = state.cases.find(c => c.id === selected) || state.cases[0];
  const decision = c?.status === "scored" && !c.decision ? [
    ...(() => {
      const [label, value] = noteControl(c.id + "/decision", "Optional decision note");
      const input = label.querySelector("textarea");
      input.required = false;
      return [details("Add decision note", label, Boolean(input.value)), wrap("div", "actions", ...[
        ["Approve", "approved"], ["Reject", "rejected"],
      ].map(([label, decision]) => button(label, async () => {
        await api(`banker/${c.id}/decision`, { decision, revision: c.revision, note: input.value });
        noteDrafts.delete(c.id + "/decision");
      }, decision === "rejected")))];
    })(),
  ] : [];
  const actions = [];
  if (c?.dispute?.outcome === "open") {
    const key = c.id + "/review";
    const [label, value] = noteControl(key, "Review note for the applicant");
    const choices = [
      ["Accept dispute", "accepted", false], ["Ask for documents", "documents_requested", false],
      ["Dismiss dispute", "dismissed", false],
      ...(c.result?.findings?.length ? [["Accept correction and rescore", "accepted", true]] : []),
    ];
    actions.push(label, wrap("div", "actions", ...choices.map(([label, outcome, apply_correction]) =>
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
      loanDialog("Applicant preview", el("p", views.applicant.reference),
        ...(views.applicant.result ? previewApplicantResult(views.applicant) : []), ...onlineDetails(views.applicant, true));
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
  renderConsole(wrap("div", "workspace-grid", bankerQueue(c),
    wrap("div", "stack", ...(c ? [
      panel("Application " + c.reference, wrap("p", "meta", tag(c.decision || c.status), `Revision ${c.revision} · ${c.stage}`),
        ...decision, ...disputeDetails(c.dispute), ...actions, wrap("div", "actions", ...workbench),
        details("Submitted inputs", table(["Field", "Value"], Object.entries(c.inputs).map(([key, value]) => [
          labels[key], count(value),
        ]))), ...onlineDetails(c, true), ...showFindings(c), ...history(c.history)),
      ...workbenchMetrics(c.result), ...explanations(c.result),
    ] : [panel("Review workspace", el("p", "Open an application to inspect its score and take action.", "muted"))]))), c);
}

function translatePage() {
  document.documentElement.lang = language;
  document.title = t(titles[role][0]) + " · Spashta";
  $("role-name").textContent = t(titles[role][1]);
  $("role-context").textContent = role === "applicant" ? t("Synthetic applicant") : "Spashta LAN demo";
  $("title").textContent = t(titles[role][0]);
  $("sign-in-title").textContent = t("Sign in");
  if (!$("sign-in").hidden) signInForm(role, connect, $("login-content"));
  const switcher = $("language");
  switcher.textContent = language === "ta" ? "English" : "தமிழ்";
  switcher.lang = language === "ta" ? "en" : "ta";
  switcher.hidden = role !== "applicant";
  const indicator = $("connection");
  connection(indicator.dataset.label || "Connecting", indicator.dataset.live === "true");
}

document.body.dataset.role = role;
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
