"use strict";

const products = {
  personal: "Personal loan", gold: "Gold loan", msme: "Small-business loan", card: "Card credit line",
  rd_saver: "Monthly saver", fd: "Fixed deposit", credit_builder_card: "Credit-builder card", consolidation: "Loan consolidation",
};
const purposes = {
  home_repair: "Home repair", education: "Education", medical: "Medical expenses", business: "Business",
  wedding: "Wedding", other: "Other",
};
const signals = {
  regular_income: "Income arrives regularly", monthly_surplus: "Monthly income left after instalments",
  thin_buffer: "Savings could help build a buffer", idle_balance: "Cash usually sits in the account",
  low_debt: "Current instalments take a smaller share of income", long_relationship: "Long banking relationship",
  thin_file: "Short credit history", past_late_payment: "A late payment appears in the record",
  can_pledge: "Savings can back a deposit", clean_repayment: "No late or missed payments in the record",
  room_for_emi: "Room for another instalment", few_enquiries: "Few recent credit enquiries",
  needs_quick_credit: "Recent credit enquiries", many_loans: "Several open loans",
  high_card_use: "High card usage", heavy_emi: "Current instalments take a large share of income",
};
const rules = {
  age: "Applicant age requirement", months: "Repayment term outside the product range", gold_value: "Insufficient pledge value",
  monthly_income: "Income below the product minimum", amount: "Amount above the product limit", purpose: "Business purpose required",
  business_months: "Business history too short", pledge_declined: "Applicant prefers unsecured borrowing",
  business_use: "Check suitability for business use", short_business_history: "Short business history",
  long_card_tenor: "A longer card term may increase borrowing cost",
};
const breakdown = [
  ["Monthly instalment", "emi_inr"], ["All-in APR", "apr_pct"], ["Fee", "fee_inr"],
  ["Total interest", "interest_inr"], ["Total repayable", "total_repayable_inr"],
];
const inr = (value) => "₹" + count(value);
const dateTime = (value) => new Date(typeof value === "number" ? value * 1000 : value).toLocaleString(
  language === "ta" ? "ta-IN" : "en-IN");
let selectedProduct = "personal";
let quoteController;
let quoteTimer;
const applicantProfiles = { meena: "Meena", arjun: "Arjun", farida: "Farida" };
const applicantName = fixture => Object.hasOwn(applicantProfiles, fixture) ? applicantProfiles[fixture] : "";
const caseApplicantName = item => applicantName(item?.online?.fixture) || item?.display_name;
let draftFixture = "meena";
let lastActivity = 0;
let statusInfo;
let bankerFilter = "";
let bankerSearch = "";

function option(value, title) {
  const node = el("option", t(title));
  node.value = value;
  return node;
}

function numberInput(name, value, min, max) {
  const input = el("input");
  Object.assign(input, { name, type: "number", value, min, max, step: 1, required: true });
  return input;
}

function loanDialog(title, ...contents) {
  const dialog = el("dialog", undefined, "panel loan-dialog");
  dialog.setAttribute("aria-label", t(title));
  const error = el("p", "", "notice");
  error.dataset.dialogError = "";
  error.setAttribute("role", "status");
  error.hidden = true;
  const body = wrap("div", "stack", ...contents);
  dialog.append(wrap("div", "split", el("h2", t(title)), button(t("Close"), () => dialog.close(), true)), error, body);
  dialog.addEventListener("close", () => dialog.remove(), { once: true });
  document.body.append(dialog);
  dialog.showModal();
  return { dialog, body };
}

function loanTerms(terms) {
  const pairs = breakdown.map(([label, key]) => [t(label), key === "apr_pct" ? terms[key].toFixed(2) + "%" : inr(terms[key])]);
  return stats(pairs);
}

function termPair(label, value) {
  return wrap("div", "term-pair", el("dt", t(label)), el("dd", value));
}

function reviewTerms(quote) {
  return wrap("section", "review-terms",
    wrap("dl", "review-totals",
      termPair("You pay each month", inr(quote.emi_inr)),
      termPair("You repay in total", inr(quote.total_repayable_inr))),
    wrap("dl", "review-costs",
      termPair("Total interest", inr(quote.interest_inr)),
      termPair("Processing fee", inr(quote.fee_inr)),
      termPair("Yearly cost including fees (APR)", quote.apr_pct.toFixed(2) + "%")));
}

function readInputs(target) {
  return Object.fromEntries(formDefinition.fields.map(f => [f.key, Number(target.elements.namedItem(f.key).value)]));
}

function formSelection() {
  const purpose = el("select");
  purpose.name = "purpose";
  purpose.append(...Object.entries(purposes).map(([key, label]) => option(key, label)));
  purpose.value = "other";
  return wrap("label", "", editorLabel("What is the loan for?"), purpose);
}

function editorLabel(label) {
  const node = el("span", t(label));
  node.dataset.label = label;
  return node;
}

function productOptions() {
  const gold = numberInput("gold_value", 0, 0, 1000000);
  const pledge = el("input");
  Object.assign(pledge, { type: "checkbox", name: "willing_to_pledge" });
  const compare = button(t("Compare offers"), compareOffers, true);
  compare.dataset.label = "Compare offers";
  const choices = details(t("Compare loan offers"), wrap("div", "stack offer-controls", wrap("div", "fields offer-fields",
    wrap("label", "", editorLabel("Gold value (₹)"), gold),
    wrap("label", "review-consent offer-pledge", pledge, editorLabel("Include gold-backed loans"))),
    wrap("div", "actions", compare)));
  choices.querySelector("summary").dataset.label = "Compare loan offers";
  return choices;
}

function refreshQuote() {
  if (!form || !$("quote-live")) return;
  clearTimeout(quoteTimer);
  quoteController?.abort();
  const amount = form.elements.loan_amount;
  const months = form.elements.loan_tenure_months;
  const output = $("quote-live");
  const costs = $("loan-cost-details");
  if (!amount.validity.valid || !months.validity.valid) {
    output.replaceChildren();
    costs.hidden = true;
    return;
  }
  const data = { amount: Number(amount.value), months: Number(months.value) };
  const controller = new AbortController();
  quoteController = controller;
  quoteTimer = setTimeout(async () => {
    try {
      const response = await fetch("/lan/applicant/quote?product=" + selectedProduct, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data), signal: controller.signal,
      });
      if (!response.ok) throw new Error("Quote unavailable for these terms.");
      const result = await response.json();
      if (controller !== quoteController) return;
      output.replaceChildren(wrap("div", "split", el("p", t("Estimated monthly payment")),
        el("strong", inr(result.emi_inr), "monthly-payment")));
      costs.querySelector(".loan-cost-values").replaceChildren(loanTerms(result));
      costs.hidden = false;
    } catch (error) {
      if (!controller.signal.aborted) {
        costs.hidden = true;
        output.replaceChildren(el("p", t(error.message), "muted"));
      }
    }
  }, 170);
}

async function compareOffers() {
  if (!form.reportValidity()) return;
  const inputs = readInputs(form);
  const response = await api("applicant/offers", {
    amount: inputs.loan_amount, months: inputs.loan_tenure_months,
    monthly_income: inputs.monthly_income, work_tenure_months: inputs.work_tenure_months,
    fixture: draftFixture, purpose: form.elements.purpose.value,
    gold_value: Number(form.elements.gold_value.value), willing_to_pledge: form.elements.willing_to_pledge.checked,
  });
  const { dialog, body } = loanDialog("Loan offers");
  const items = Object.fromEntries(response.offers.map(item => [item.id, item]));
  const list = el("div", undefined, "stack");
  const renderOffers = (cheapestOnly = false) => {
    list.replaceChildren(...response.disclosed_order.slice(0, cheapestOnly ? 1 : undefined).map(id => {
      const item = items[id];
      return panel(t(products[id]), el("p", t("Total cost of credit") + " · " + inr(item.total_cost_inr)),
        stats([[t("Monthly instalment"), inr(item.emi_inr)], [t("Nominal annual rate"), item.apr_pct + "%"],
          [t("Fee"), inr(item.fee_inr)]]),
        ...item.suitability_warnings.map(warning => el("p", t(rules[warning] || warning), "muted")),
        button(t("Use this offer"), () => choose(id), true));
    }), ...(!cheapestOnly ? response.offers.filter(item => !item.eligible).map(item => panel(t(products[item.id]),
      el("p", item.failed_rules.map(key => t(rules[key] || key)).join(" · "), "muted"))) : []));
  };
  const choose = id => { selectedProduct = id; refreshQuote(); dialog.close(); };
  renderOffers();
  if (response.steering_flag && response.shown_order.length) {
    body.append(el("p", t("The suggested order differs from the lowest total cost.") + " " + inr(response.extra_cost_inr), "notice"));
  }
  if (response.disclosed_order.length) {
    body.append(wrap("div", "actions", button(t("Show cheapest only"), () => renderOffers(true), true),
      button(t("Show all offers"), () => renderOffers(), true),
      ...(response.steering_flag ? [button(t("Use suggested offer"), () => choose(response.shown_order[0]), true)] : [])));
  } else {
    body.append(el("p", t("No eligible offer for these terms."), "muted"));
  }
  body.append(list);
}

function confirmCode(body, challenge, id, label, send) {
  const field = el("input");
  Object.assign(field, { name: "confirmation", inputMode: "numeric", pattern: "[0-9]{6}", required: true, maxLength: 6,
    autocomplete: "one-time-code" });
  const submit = el("button", t(label));
  const codeForm = wrap("form", "stack", wrap("label", "", t("One-time code"), field), wrap("div", "actions", submit));
  codeForm.onsubmit = event => {
    event.preventDefault();
    perform(() => send({ challenge_id: challenge.challenge_id, code: field.value, request_id: id }), submit);
  };
  body.replaceChildren(
    wrap("p", "notice", t("Simulated text message") + " · ", el("strong", challenge.demo_code, "mono")),
    el("p", t("The six-digit code expires in three minutes."), "muted"), codeForm);
  field.focus();
}

async function reviewSubmission() {
  const caseId = form.dataset.case || null;
  const id = requestId();
  const draft = {
    inputs: readInputs(form), request_id: id, case_id: caseId,
    revision: caseId ? Number(form.dataset.revision) : null,
    purpose: form.elements.purpose.value, fixture: draftFixture, offer: selectedProduct,
    gold_value: Number(form.elements.gold_value.value),
    willing_to_pledge: form.elements.willing_to_pledge.checked,
  };
  const loanQuote = await api("applicant/quote?product=" + draft.offer,
    { amount: draft.inputs.loan_amount, months: draft.inputs.loan_tenure_months });
  const consents = {};
  const consentCopy = {
    bureau: "Use my credit record to review my loan.",
    statement: "Use my bank statement to check my income and details.",
    processing: "Use my details to process this application and keep a record of the decision.",
    updates: "Show me updates in my chosen language (optional).",
  };
  const list = Object.keys(formDefinition.consents).map(key => {
    const input = el("input");
    Object.assign(input, { type: "checkbox", required: formDefinition.required.includes(key) });
    consents[key] = input;
    return wrap("label", "review-consent", input, el("span", t(consentCopy[key])));
  });
  const submit = el("button", t("Get my confirmation code"));
  const permissions = wrap("fieldset", "review-permissions",
    el("legend", t("Give the bank permission")),
    el("p", t("Tick the first three boxes to continue. The last box is optional.")),
    ...list);
  const consentForm = wrap("form", "stack", permissions, submit);
  const identity = wrap("dl", "review-applicant", termPair("Applicant", state.display_name || applicantName(draft.fixture)));
  const { dialog, body } = loanDialog("Check your loan details", identity,
    el("p", t(products[loanQuote.product]) + " · " + inr(loanQuote.amount_inr) + " · " + loanQuote.months + " " + t("months")),
    reviewTerms(loanQuote), consentForm);
  dialog.classList.add("loan-review");
  consentForm.onsubmit = event => {
    event.preventDefault();
    perform(async () => {
      draft.consents = Object.fromEntries(Object.entries(consents).map(([key, check]) => [key, check.checked]));
      const challenge = await api("applicant/sign", draft);
      const title = t("Enter your confirmation code");
      dialog.querySelector("h2").textContent = title;
      dialog.setAttribute("aria-label", title);
      dialog.scrollTop = 0;
      confirmCode(body, challenge, id, "Confirm and submit", async confirmation => {
        const path = caseId ? `applicant/${caseId}/rescore` : "applicant/applications";
        await api(path, confirmation);
        dialog.close();
        fillForm(formDefinition.example);
        render(await api("applicant/state"));
        customerSection("applications", true);
        setNotice("Application sent. You can check the bank’s reply here.");
      });
      body.prepend(identity);
    }, submit);
  };
}

function evidenceCards(findings) {
  return findings.filter(finding => finding && finding.field).map(finding =>
    wrap("div", "case", el("strong", t(labels[finding.field] || finding.field)),
      el("p", t(finding.source) + " · " + finding.evidence_ref, "muted"),
      el("p", t("Reported") + " " + finding.reported + " → " + t("Evidence suggests") + " " + finding.correction),
      el("p", t(finding.changes_recommendation ? "The correction changes the model recommendation." :
        "The correction leaves the model recommendation in place."), "muted")));
}

function onlineDetails(c, staff = false, readOnly = false) {
  const online = c.online;
  if (!online) return [];
  const rows = Object.entries(online.consents).map(([key, consent]) => [
    t(consent.wording), consent.withdrawn ? t("Withdrawn") : consent.given ? t("Granted") : t("Skipped"),
    ...(staff ? [consent.version + " · " + dateTime(consent.withdrawn || consent.at)] : []),
  ]);
  const consentTable = table([t("Consent"), t("Status"), ...(staff ? ["Version and time"] : [])], rows);
  const withdrawals = !staff && !readOnly ? Object.entries(online.consents).filter(([, consent]) => consent.given && !consent.withdrawn)
    .map(([key, consent]) => button(t("Withdraw") + " · " + t(consent.wording), () => {
      const prompt = loanDialog("Withdraw consent", el("p", t(consent.wording)));
      prompt.body.append(button(t("Confirm withdrawal"), async () => {
        await api(`applicant/${c.id}/consents/${key}/withdraw`, undefined, "POST");
        prompt.dialog.close();
      }));
    }, true)) : [];
  const approved = c.decision === "approved";
  const accepted = online.acceptance;
  return [
    details(t("Application timeline"), wrap("div", "stack", el("p", t("Loan purpose") + " · " + t(purposes[online.purpose])),
      wrap("ol", "stages", ...online.timeline.map(item =>
        wrap("li", "", el("span", dateTime(item.at), "muted"), el("span", t(item.step))))))),
    details(t("Application consents"), wrap("div", "stack", consentTable, ...withdrawals)),
    ...(approved ? [details(t(staff ? "Key Fact Statement" : "Loan terms (Key Fact Statement)"), wrap("div", "stack", el("h3", t(products[online.offer])),
      loanTerms(online.quote), el("p", online.quote.cooling_off_days + " " + t("days to cool off after acceptance.")),
      ...(accepted ? [el("p", t("Offer accepted"), "tag"),
        el("p", t("Cooling-off ends") + " · " + dateTime(accepted.cooling_off_ends))] :
        staff || readOnly ? [] : [button(t("Accept this loan"), () => acceptOffer(c))])), true)] : []),
  ];
}

async function acceptOffer(c) {
  const challenge = await api(`applicant/${c.id}/accept-code`, undefined, "POST");
  const { dialog, body } = loanDialog("Accept offer");
  confirmCode(body, challenge, requestId(), "Confirm acceptance", async confirmation => {
    await api(`applicant/${c.id}/accept`, confirmation);
    dialog.close();
  });
}

function whatIf(c) {
  const amount = numberInput("amount", c.inputs.loan_amount, 25000, 1000000);
  const months = numberInput("months", c.inputs.loan_tenure_months, 6, 60);
  const proof = plainProof();
  proof.value = c.inputs.income_proof;
  const correction = el("select");
  correction.append(option("", "Use current record"), ...c.result.findings.map(item => option(item.field, labels[item.field])));
  const complete = (c.checks || []).length;
  const content = el("div", undefined, "stack");
  const submit = el("button", t("Check these changes"));
  submit.disabled = complete >= 5;
  const form = wrap("form", "stack", wrap("div", "fields",
    wrap("label", "", t(labels.loan_amount), amount), wrap("label", "", t(labels.loan_tenure_months), months),
    wrap("label", "", t(labels.income_proof), proof), wrap("label", "", t("Evidence correction"), correction)),
    wrap("div", "actions", submit));
  const balance = el("p", (5 - complete) + " " + t("checks remaining for this revision"), "muted");
  const modal = loanDialog("Try a change before you send it", balance, form, content, ...evidenceCards(c.result.findings));
  let used = complete;
  form.onsubmit = event => {
    event.preventDefault();
    perform(async () => {
      const tested = await api(`applicant/${c.id}/check`, {
        amount: Number(amount.value), months: Number(months.value), income_proof: Number(proof.value),
        correction: correction.value || null,
      });
      used += 1;
      balance.textContent = (5 - used) + " " + t("checks remaining for this revision");
      content.replaceChildren(el("p", t(tested.below_cutoff ? "This version passed the model’s initial check." : "The bank may still need to review these details."), "notice"),
        loanTerms(tested.quote));
    }, submit).then(() => { submit.disabled = used >= 5; });
  };
  return modal;
}

function programCard(item, controls, staff = false) {
  return panel(t(products[item.id]),
    ...(staff ? [el("p", item.eligible ? "Eligible · Fit " + percent(item.fit) : "Eligibility blocks: " + item.failed_rules.join(", "), "muted"),
      ...(item.do_not_pitch ? [el("p", "Do not pitch under the instalment-burden guard.", "notice")] : []),
      details("Signals, talking points and disclosures", wrap("div", "stack",
        table(["Signal", "Contribution", "Observed value", "Deletion test"], item.signals.map(s =>
          [t(signals[s.id] || s.id), String(s.contribution), String(s.value), s.confirmed ? "Supported" : "Minor"])),
        wrap("ul", "", ...item.talking_points.map(point => el("li", point.text))),
        wrap("ul", "", ...item.disclose.map(line => el("li", line)))))] :
      [wrap("ul", "", ...item.reasons.map(r =>
        el("li", t(signals[r.id] || r.id) + " · " + t(r.confirmed ? "Supported" : "Minor signal") +
          (r.bucket ? " · " + t(programBands[r.bucket]) : ""))))]),
    ...controls);
}

const programBands = {
  under_1: "under one month of income", "1_3": "one to three months of income", over_3: "over three months of income",
  under_20: "instalments under 20% of income", "20_40": "instalments 20–40% of income", over_40: "instalments over 40% of income",
};

async function openPrograms() {
  const model = await api("applicant/programs");
  const { body } = loanDialog("Programs for you");
  const consultations = state.consults || [];
  for (const item of model.programs) {
    const open = consultations.find(c => c.program_id === item.id && c.status === "open");
    const control = open ? el("p", t("Consultation requested"), "tag") : button(t("Ask a banker"), async () => {
      const result = await api("applicant/consults", { program_id: item.id });
      control.replaceWith(el("p", t("Consultation requested") + " · " + result.id.slice(0, 8), "tag"));
    }, true);
    body.append(programCard(item, [control]));
  }
  if (!model.programs.length) body.append(el("p", t("No program currently fits this profile."), "muted"));
}

function consultationList(items, staff, expanded = new Set()) {
  if (!staff) {
    if (!items.length) return [];
    const labels = { open: "Awaiting reply", follow_up: "Follow-up", enrolled: "Enrolled", not_interested: "Not interested" };
    const rows = items.map(item => {
      const status = labels[item.outcome || item.status] || item.status;
      const summary = wrap("span", "consultation-summary", el("strong", t(products[item.program_id])),
        el("span", t(status), "tag"));
      const row = wrap("details", "consultation-row", wrap("summary", "", summary),
        wrap("div", "consultation-details",
          el("p", t("Reference") + " · " + item.id.slice(0, 8), "mono muted"),
          ...(item.reference ? [el("p", item.reference, "mono muted")] : []),
          ...(item.note ? [el("p", item.note, "note")] : []),
          wrap("ul", "", ...item.history.map(h => el("li", t(labels[h.step] || h.step) +
            (h.note && h.note !== item.note ? " · " + h.note : ""))))));
      row.dataset.consultId = item.id;
      row.open = expanded.has(item.id);
      return row;
    });
    return [el("h3", t("Your consultations")), ...rows];
  }
  const nodes = items.map(item => {
    const content = [el("p", t(item.outcome || item.status), "tag"),
      ...(item.reference ? [el("p", item.reference, "mono muted")] : []),
      ...(item.note ? [el("p", item.note, "note")] : []),
      wrap("ul", "", ...item.history.map(h => el("li", t(h.step) + (h.note ? " · " + h.note : ""))))];
    if (item.status === "open") {
      const [note, value] = noteControl(item.id, "Review note for the applicant");
      content.push(note, wrap("div", "actions", ...[
        ["Follow up", "follow_up"], ["Enrolled", "enrolled"], ["Not interested", "not_interested"],
      ].map(([label, outcome]) => button(label, async () => {
        await api(`banker/consults/${item.id}`, { outcome, note: value() });
        noteDrafts.delete(item.id);
      }, true))));
    }
    return programCard(item.program, content, true);
  });
  return nodes.length ? [details(t("Program consultations"), wrap("div", "stack", ...nodes))] : [];
}

function bankerQueue(c) {
  const search = el("input");
  Object.assign(search, { type: "search", value: bankerSearch, placeholder: "Name, reference or application ID" });
  const filter = el("select");
  filter.append(...[
    ["", "All applications"], ["pending", "Ready for decision"], ["scoring", "Queued or scoring"],
    ["failed", "Scoring failed"], ["approved", "Approved"], ["rejected", "Rejected"],
    ["dispute", "Disputes and document requests"], ["accepted", "Offer accepted"], ["withdrawn", "Consent withdrawn"],
  ].map(([value, label]) => option(value, label)));
  filter.value = bankerFilter;
  const list = el("div", undefined, "banker-queue-list");
  const repaint = () => {
    bankerFilter = filter.value;
    bankerSearch = search.value;
    const query = bankerSearch.trim().toLowerCase();
    const result = state.cases.filter(item => {
      const status = item.online?.acceptance ? "accepted" : item.decision ||
        (bankerDecisionReady(item) ? "pending" : item.status === "queued" ? "scoring" : item.status);
      const dispute = ["open", "documents_requested"].includes(item.dispute?.outcome);
      const withdrawn = Object.values(item.online?.consents || {}).some(x => x.withdrawn);
      const matched = bankerFilter === "dispute" ? dispute : bankerFilter === "withdrawn" ? withdrawn : status === bankerFilter;
      const name = caseApplicantName(item);
      const account = item.display_name || "";
      return (!bankerFilter || matched) && `${name} ${account} ${item.reference} ${item.id}`.toLowerCase().includes(query);
    });
    result.sort((a, b) => bankerQueuePriority(a) - bankerQueuePriority(b) || b.updated_at - a.updated_at);
    list.replaceChildren(...result.map(item => {
      const control = button("", () => openCase(item), true);
      const name = caseApplicantName(item);
      const account = item.display_name;
      control.append(wrap("span", "banker-queue-reference",
        ...(name ? [el("strong", name)] : []), el("span", item.reference, "mono"),
        ...(account && account !== name ? [el("span", "Account · " + account)] : []),
        el("span", inr(item.inputs.loan_amount) + " · " + item.inputs.loan_tenure_months + " mo")),
      bankerCaseBadge(item));
      control.classList.add("queue-item", "banker-queue-item");
      control.setAttribute("aria-pressed", item.id === c?.id);
      return control;
    }), ...(!result.length ? [el("p", "No matching applications.", "muted")] : []));
  };
  search.oninput = repaint;
  filter.onchange = repaint;
  repaint();
  const panelNode = panel("Application queue", stats([
    ["Applications", count(state.cases.length)],
    ["Ready for decision", count(state.cases.filter(bankerDecisionReady).length)],
    ["Open grievances", count(state.cases.filter(item => ["open", "documents_requested"].includes(item.dispute?.outcome)).length)],
    ["Offers accepted", count(state.cases.filter(item => item.online?.acceptance).length)],
  ]), wrap("div", "stack", wrap("label", "", "Search applications", search),
    wrap("label", "", "Filter queue", filter), list));
  panelNode.classList.add("banker-queue");
  return panelNode;
}

async function editBankCase(c) {
  const config = formDefinition || await api("banker/form");
  const values = c?.inputs || config.example;
  const fields = wrap("div", "fields", ...config.fields.map(f => {
    const input = numberInput(f.key, values[f.key], f.min, f.max);
    input.step = f.integer || f.key === "loan_amount" ? 1 : "any";
    return wrap("label", "", labels[f.key], input);
  }));
  const send = el("button", c ? "Rescore this revision" : "Score synthetic application");
  const workbenchForm = wrap("form", "stack", fields, wrap("div", "actions", send));
  const { dialog } = loanDialog(c ? "Edit application" : "New synthetic application", workbenchForm);
  const id = requestId();
  workbenchForm.onsubmit = event => {
    event.preventDefault();
    perform(async () => {
      const inputs = Object.fromEntries(config.fields.map(f => [f.key, Number(workbenchForm.elements[f.key].value)]));
      const result = await api(c ? `banker/${c.id}/rescore` : "banker/applications",
        { inputs, request_id: id, revision: c?.revision ?? null });
      selected = result.id;
      dialog.close();
      render(await api("banker/state"));
    }, send);
  };
}

function riskPanel(risk) {
  return wrap("div", "stack", stats([
    ["Risk band", risk.band], ["Default estimate", percent(risk.probability)], ["Low-risk reference", percent(risk.baseline)],
    ["Rows", count(risk.rows)], ["Runtime", duration(risk.elapsed_ms)],
  ]), table(["Group", "Effect", "After group swap", "Band after swap", "Test"], risk.groups.map(g =>
    g.log_odds === undefined ? [g.name, "Auditor only", "—", "—", "—"] :
      [g.name, g.log_odds.toFixed(3), percent(g.after), g.band_after, g.confirmed ? "Supported" : "Below threshold"])),
  ...(risk.features.length ? [table(["Field", "Owen effect", "Swap drop"], risk.features.map(f =>
    [labels[f.field], f.log_odds.toFixed(3), f.drop.toFixed(3)]))] : []),
  wrap("ul", "", ...risk.actions.map(action => el("li", action))));
}

function showFindings(c) {
  if (!c.result) return [];
  const active = c.result.scenarios || [];
  const fix = active.find(s => s.robustness !== undefined);
  return [
    ...(active.length ? [details("Tested repayment options", wrap("div", "stack",
      ...(fix ? [el("p", "Broader sensitivity check · " + fix.robustness + " of 5 nearby inputs remain below the cutoff.", "muted")] : []),
      table(["Amount", "Months", "Default estimate", "Cutoff result"], active.map(s => [
        inr(s.amount), String(s.months), percent(s.probability), s.below_cutoff ? "Below cutoff" : "Review advised",
      ]))))] : []),
  ];
}

async function caseRecord(c) {
  const record = await api(`banker/${c.id}/record`);
  const { body } = loanDialog("Decision record",
    el("p", record.chain.intact ? "Record chain intact" : "First invalid record " + record.chain.first_bad, "notice"),
    table(["Event", "Revision", "Hash"], record.events.map(event =>
      [event.action.replaceAll("_", " "), String(event.revision ?? "—"), event.digest.slice(0, 12)])));
  const result = el("p", "", "muted");
  body.append(wrap("div", "actions", ...[...c.history, c].filter(r => r.result).map(r => button(
    "Replay revision " + r.revision, async () => {
      const data = await api(`banker/${c.id}/replay?revision=${r.revision}`, undefined, "POST");
      result.textContent = (data.matches ? "Matches recorded score" : "Recorded score differs") + " · " +
        percent(data.probability) + " · model " + data.version.slice(0, 12);
    }, true))), result);
}

async function openRiskBook() {
  const band = el("select");
  band.append(option("low", "Low"), option("watch", "Watch"), option("high", "High"));
  band.value = "watch";
  let offset = 0;
  const listing = el("div", undefined, "stack");
  const { body } = loanDialog("Synthetic risk book",
    el("p", "Held-out synthetic applications with recorded repayment outcomes.", "muted"),
    wrap("label", "", "Risk band", band), listing);
  const load = async () => {
    const result = await api(`banker/risk-book?band=${band.value}&offset=${offset}`);
    listing.replaceChildren(table(["Borrower", "Default estimate", "Observed outcome"], result.items.map(item => [
      button(item.name, async () => {
        const diagnostic = await api(`banker/risk-book/${item.id}?version=${result.version}`);
        loanDialog(item.name, el("p", "Observed outcome · " + diagnostic.outcome, "muted"), riskPanel(diagnostic));
      }, true), percent(item.probability), item.label,
    ])), wrap("div", "actions",
    ...(offset > 0 ? [button("Previous page", async () => { offset = Math.max(0, offset - 10); await load(); }, true)] : []),
    ...(offset + 10 < result.total ? [button("Next page", async () => { offset += 10; await load(); }, true)] : []),
    el("span", count(result.total) + " in this band", "muted")));
  };
  band.onchange = () => {
    offset = 0;
    perform(load, band);
  };
  try { await load(); }
  catch (error) { body.append(el("p", error.message, "notice")); }
}

async function openReport() {
  const { body } = loanDialog("Model and risk report", el("p", "Measuring the held-out synthetic split…", "muted"));
  const renderReport = async (refresh = false) => {
    const report = await api(`banker/report?refresh=${refresh}`);
    const x = report.explanations;
    const a = report.offer_audit;
    const e = report.detector_screen;
    body.replaceChildren(panel("Active ensemble", stats([
      ["Model", report.version.slice(0, 12)], ["Held-out records", count(report.n)], ["ROC AUC", report.auc.toFixed(4)],
      ["Brier score", report.brier.toFixed(4)], ["Decision cutoff", percent(report.cutoff)],
    ])), panel("Risk calibration", table(["Band", "Rows", "Predicted", "Observed"],
      Object.entries(report.bands).map(([name, b]) => [name, count(b.n), b.predicted == null ? "—" : percent(b.predicted),
        b.observed == null ? "—" : percent(b.observed)])),
      details("Calibration by score decile", table(["Decile", "Predicted", "Observed"], report.deciles.map((d, i) =>
        [String(i + 1), percent(d.predicted), percent(d.observed)])))),
    panel("Challenger comparison", stats([
      ["Benchmark", report.challenger.name], ["Benchmark ROC AUC", report.challenger.auc.toFixed(4)],
      ["Stack approval rate", percent(report.challenger.stack_approval)], ["Benchmark approval rate", percent(report.challenger.approval)],
      ["Decision disagreement", percent(report.challenger.disagreement)],
    ])),
    panel("Explanation checks", stats([
      ["Sampled declines", count(x.n)], ["Top reason supported", percent(x.top_confirmed)], ["Top reason stable", percent(x.top_stable)],
      ["Mean top-five overlap", x.overlap_mean.toFixed(2)], ["Rows p50 / p95", count(x.rows_p50) + " / " + count(x.rows_p95)],
      ["Runtime p50 / p95", duration(x.ms_p50) + " / " + duration(x.ms_p95)],
    ])),
    panel("Attribution repeatability",
      el("p", `${report.benchmark.n} scored profiles · ${report.benchmark.runs_per_record} seeded runs each`, "muted"),
      table(["Method", "Top-three stable", "Rows p50", "Runtime p50"], ["shap", "lime"].map(name => {
        const row = report.benchmark[name];
        return [name.toUpperCase(), row.stability == null ? "—" : percent(row.stability),
          row.rows_p50 == null ? "—" : count(row.rows_p50), row.elapsed_ms_p50 == null ? "—" : duration(row.elapsed_ms_p50)];
      }))),
    panel("Bureau late-payment screen",
      el("p", "The held-out split labels planted late-payment errors. This screen precedes a source-record match.", "muted"),
      stats([["Planted found", count(e.tp)], ["Other flags", count(e.fp)], ["Planted missed", count(e.fn)],
        ["Precision", e.precision == null ? "—" : percent(e.precision)], ["Recall", e.recall == null ? "—" : percent(e.recall)]])),
    panel("Offer-ranking audit", stats([
      ["Synthetic profiles", count(a.n)], ["Order changes", count(a.flagged)],
      ["Top choice flips with occupation", count(a.flips)], ["Median excess cost", inr(a.median_extra)],
    ])), wrap("div", "actions", button("Browse risk book", openRiskBook, true),
      button("Recompute report", () => renderReport(true), true)));
  };
  try { await renderReport(); }
  catch (error) { body.replaceChildren(el("p", error.message, "notice")); }
}

async function openAudit(c) {
  const { body } = loanDialog("Auditor view");
  const access = async () => {
    const report = await api("auditor/overview");
    body.replaceChildren(panel("Integrity", el("p", report.chain.intact ? "Record chain intact" : "Record chain needs review"),
      el("p", report.model ? (report.model.actual === report.model.expected ? "Active model matches its manifest" :
        "Model integrity mismatch") : "Waiting for the first model."),
      button("Verify a modified copy", async () => {
        const test = await api("auditor/tamper-demo", undefined, "POST");
        body.prepend(el("p", "Copy fails at record " + test.copy.first_bad + " · Original " +
          (test.real.intact ? "intact" : "needs review"), "notice"));
      }, true)), panel("Active sessions", table(["Role", "Actor", "Active at"], report.sessions.map(s =>
      [s.role, s.actor, dateTime(s.active_at)]))), panel("Access log", table(["Time", "Role", "Actor", "Action", "Target"],
      report.history.map(h => [dateTime(h.at), h.role, h.actor, h.action.replaceAll("_", " "), h.target]))));
    body.append(wrap("div", "actions", button("Sign out of audit", async () => {
      await api((statusInfo?.separate_auditor ? "auditor" : "monitor") + "/logout", undefined, "POST");
      body.closest("dialog").close();
    }, true)));
    if (c?.result) {
      body.prepend(button("Open restricted risk details", async () => {
        const result = await api(`auditor/${c.id}/risk`);
        body.prepend(panel("Restricted diagnostics", riskPanel(result.review), contributionTable(result.sensitive_shap)));
      }, true));
    }
  };
  try { await access(); }
  catch (error) {
    if (error.status !== 401) { body.replaceChildren(el("p", error.message, "notice")); return; }
    const kind = statusInfo?.separate_auditor ? "auditor" : "monitor";
    signInForm(kind, access, body);
  }
}

async function openSignInHistory() {
  const session = await api(role + "/session");
  loanDialog("Sign-in history", table([t("Time"), t("Action")], session.history.map(h => [
    dateTime(h.at), t(h.action === "signed_in" ? "Signed in" : "Signed out"),
  ])));
}

function userToolbar() {
  if (role === "monitor") return;
  const ends = [...(role === "applicant" ? [] : [button(t("Sign-in history"), openSignInHistory, true)]), button(t("Sign out"), async () => {
    await api(role + "/logout", undefined, "POST");
    showSignIn();
  }, true)];
  $("toolbar").replaceChildren(wrap("div", "actions", ...(role === "applicant" ?
    [] :
    [button("New applicant", () => editBankCase(), true), button("Model report", openReport, true),
      button("Audit", () => openAudit(state.cases.find(c => c.id === selected) || state.cases[0]), true)]), ...ends));
}

function trackActivity() {
  if (!authenticated || role === "monitor" || Date.now() - lastActivity < 60000) return;
  lastActivity = Date.now();
  api(role + "/session").then(info => { statusInfo = info; }).catch(() => {});
}

document.addEventListener("pointerdown", trackActivity);
document.addEventListener("keydown", trackActivity);
