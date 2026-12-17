"use strict";

const customerTabs = { apply: "Apply", applications: "My applications", help: "Help & payments" };
const basicFields = {
  loan_amount: "How much do you need? (₹)",
  loan_tenure_months: "How many months to repay?",
  monthly_income: "How much do you earn each month? (₹)",
  income_proof: "What can you show as proof of income?",
};
let customerPage = "apply";
let customerNav;
let customerHelp;

function plainProof() {
  const input = el("select");
  input.name = "income_proof";
  input.required = true;
  input.append(...["Salary slip", "Income tax return", "Bank statement", "My own estimate"].map((label, code) => {
    const item = option(code, label);
    item.dataset.label = label;
    return item;
  }));
  return input;
}

function initApplicant() {
  customerNav = wrap("nav", "customer-nav");
  customerNav.setAttribute("aria-label", t("Customer menu"));
  const extras = wrap("div", "fields");
  const basicLabels = new Map();
  for (const field of formDefinition.fields) {
    const input = field.key === "income_proof" ? plainProof() : el("input");
    if (input.tagName === "INPUT") {
      Object.assign(input, {
        type: "number", name: field.key, min: field.min, max: field.max,
        step: field.integer || field.key === "loan_amount" ? 1 : "any",
        required: true, readOnly: formDefinition.locked.includes(field.key),
      });
    }
    const label = wrap("label", "", editorLabel(basicFields[field.key] || labels[field.key]), input);
    if (basicFields[field.key]) basicLabels.set(field.key, label);
    else extras.append(label);
  }
  const purpose = formSelection();

  const send = el("button", t("Review my application"));
  send.type = "submit";
  const reset = button(t("Reset to demo details"), () => fillForm(formDefinition.example), true);
  reset.id = "load-example";
  const quote = el("section", undefined, "customer-quote");
  quote.id = "quote-live";
  quote.setAttribute("aria-live", "polite");
  const costs = details(t("See interest, fees and total"), el("div", undefined, "loan-cost-values"));
  costs.id = "loan-cost-details";
  costs.className = "loan-cost-details";
  costs.hidden = true;
  costs.querySelector("summary").dataset.label = "See interest, fees and total";
  const loanFields = wrap("fieldset", "customer-form-section",
    wrap("legend", "", editorLabel("Loan details")),
    wrap("div", "fields customer-fields", basicLabels.get("loan_amount"), basicLabels.get("loan_tenure_months")),
    quote, purpose);
  const incomeFields = wrap("fieldset", "customer-form-section",
    wrap("legend", "", editorLabel("Your income")),
    wrap("div", "fields customer-fields", basicLabels.get("monthly_income"), basicLabels.get("income_proof")));
  const other = details(t("Other application details"), wrap("div", "stack", extras, reset));
  other.querySelector("summary").dataset.label = "Other application details";
  form = wrap("form", "stack customer-form",
    wrap("dl", "customer-applicant-name-row", termPair("Applicant", "")), loanFields, incomeFields,
    wrap("div", "customer-extra", other, productOptions()), costs, wrap("div", "actions customer-submit", send));
  form.id = "customer-loan-form";
  form.querySelector(".customer-applicant-name-row dt").dataset.label = "Applicant";
  form.querySelector(".customer-applicant-name-row dd").className = "customer-applicant-name";
  form.addEventListener("input", event => {
    if (["loan_amount", "loan_tenure_months"].includes(event.target.name)) refreshQuote();
  });
  form.addEventListener("invalid", event => {
    const group = event.target.closest("details");
    if (group) group.open = true;
  }, true);
  editor = panel(t("Apply for a loan"), el("p", t("Enter the amount you need and see what you could pay each month."), "muted"), form);
  applications = panel(t("My applications"));
  customerHelp = panel(t("Help & payments"));
  workspace.replaceChildren(wrap("div", "customer-shell stack", customerNav, editor, applications, customerHelp));
  customerPage = "apply";
  fillForm(formDefinition.example);
  form.onsubmit = event => {
    event.preventDefault();
    perform(reviewSubmission, send).then(updateSubmit);
  };
}

function fillForm(values, existing, fixture = draftFixture) {
  draftFixture = existing?.online?.fixture || fixture;
  form.dataset.case = existing?.id || "";
  form.dataset.revision = existing?.revision || "";
  form.elements.purpose.value = existing?.online?.purpose || "other";
  form.elements.gold_value.value = existing?.online?.gold_value || 0;
  form.elements.willing_to_pledge.checked = existing?.online?.willing_to_pledge || false;
  selectedProduct = existing?.online?.offer || "personal";
  for (const [field, value] of Object.entries(values)) form.elements.namedItem(field).value = value;
  translateEditor();
  refreshQuote();
}

function translateEditor() {
  if (!form) return;
  renderApplicantIdentity();
  const update = Boolean(form.dataset.case);
  form.querySelector(".customer-applicant-name").textContent = caseApplicantName(state) || t("Applicant");
  form.querySelector("button[type=submit]").textContent = t(update ? "Review my changes" : "Review my application");
  editor.querySelector("h2").textContent = t(update ? "Update your application" : "Apply for a loan");
  editor.querySelector("p").textContent = t("Enter the amount you need and see what you could pay each month.");
  $("load-example").textContent = t("Reset to demo details");
  for (const label of form.querySelectorAll("[data-label]")) label.textContent = t(label.dataset.label);
}

function updateSubmit() {
  if (form) form.querySelector("button[type=submit]").disabled =
    !state?.model_ready;
}

function customerSection(page, moveFocus = false) {
  customerPage = page;
  if (!customerNav) return;
  for (const [name, panelNode] of Object.entries({ apply: editor, applications, help: customerHelp })) {
    panelNode.hidden = name !== page;
  }
  for (const item of customerNav.querySelectorAll("button")) {
    item.setAttribute("aria-current", item.dataset.section === page ? "page" : "false");
  }
  if (moveFocus) {
    const heading = { apply: editor, applications, help: customerHelp }[page].querySelector("h2");
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
    heading.scrollIntoView({ block: "nearest" });
  }
}

function customerStatus(c) {
  if (c.online?.acceptance) return ["You accepted the loan", "You’ll find your loan terms below.", "approved"];
  if (c.dispute?.outcome === "documents_requested") {
    const replyHint = c.dispute.history?.length || c.dispute.review_note ?
      "Read the bank’s message and reply below." : "You can reply to the bank below.";
    return ["More information needed", replyHint, "pending"];
  }
  if (c.dispute?.outcome === "open") return ["The bank is checking your request", "The bank will post its reply here.", "pending"];
  if (c.decision === "approved") return ["Loan approved", "Read the loan terms. You can accept the offer when you’re ready.", "approved"];
  if (c.decision === "rejected") return ["Loan declined", "You can check the reason or ask the bank to review it.", "rejected"];
  if (c.status === "failed") return ["We couldn’t check your application", "Try submitting your details again.", "pending"];
  return ["Application under review", "The bank’s decision will appear here.", "pending"];
}

const customerReasonLabels = {
  max_dpd_12m: "Late payments listed on your credit record",
  enquiries_6m: "Recent credit checks",
  loan_tenure_months: "How long you asked to repay the loan",
  card_utilisation_pct: "How much of your credit card limit you use",
  income_proof: "How you showed your income",
  work_tenure_months: "How long you’ve been in your current work",
  income_regularity: "How regularly you receive income",
  months_with_lender: "How long you’ve been with this lender",
};

function repaymentReason(c) {
  const sameAmount = (c.result.scenarios || []).filter(option => option.amount === c.inputs.loan_amount);
  const passing = sameAmount.find(option => option.below_cutoff);
  const requested = t("You asked to pay back {amount} over {months} months.")
    .replace("{amount}", inr(c.inputs.loan_amount))
    .replace("{months}", count(c.inputs.loan_tenure_months));
  let tested = "";
  if (passing) {
    tested = t("At the same loan amount, the automated check passed with {months} months to repay. The bank would still need to decide.")
      .replace("{months}", count(passing.months));
  } else if (sameAmount.length) {
    const formatter = new Intl.ListFormat(language === "ta" ? "ta-IN" : "en-IN");
    const periods = formatter.format(sameAmount.map(option => count(option.months)));
    tested = t("At the same loan amount, the check still flagged the application at {periods} months.")
      .replace("{periods}", periods);
  }
  return wrap("div", "customer-repayment-reason", el("p", requested), ...(tested ? [el("p", tested)] : []));
}

function customerRecordCheck(finding) {
  const latePayment = finding.field === "max_dpd_12m";
  const enquiry = finding.field === "enquiries_6m";
  const paymentValue = days => Number(days) === 0 ? t("Paid on time") : count(days) + " " + t("days late");
  const title = latePayment ? "A late payment may be recorded incorrectly" :
    enquiry ? "A credit check may be listed twice" : "Two records show different information";
  const source = latePayment ? "Your bank statement shows a matching payment made on time." :
    enquiry ? "Two entries have the same date and lender reference." : finding.source;
  return wrap("section", "customer-record-check",
    el("h5", t(title)), el("p", t(source)),
    wrap("dl", "customer-record-values",
      termPair("Credit record", latePayment ? paymentValue(finding.reported) : count(finding.reported)),
      termPair("What the evidence suggests", latePayment ? paymentValue(finding.correction) : count(finding.correction))),
    el("p", t(finding.below_cutoff ?
      "After correcting this entry in the test, the application passed the automated check. The bank would still need to decide." :
      "After correcting this entry in the test, the automated check still flagged the application for review.")),
    el("p", t("Record reference") + " · " + finding.evidence_ref, "muted"));
}

function customerExplanation(c, readOnly) {
  const findings = (c.result.findings || []).filter(finding => finding?.field);
  const reasons = c.result.reasons.filter(reason => reason.direction === "higher");
  const parts = [];
  if (c.decision === "rejected") {
    const flagged = c.result.recommendation === "Review advised";
    parts.push(el("p", t(flagged ?
      "The automated check flagged this application for review. The bank made the final decision." :
      "The application passed the automated check. The bank made the final decision.")));
    if (flagged && reasons.length) {
      parts.push(el("p", t("What raised the estimated risk of missed payments"), "customer-reason-title"),
        wrap("ul", "customer-reasons", ...reasons.map(reason => wrap("li", "",
          el("strong", t(customerReasonLabels[reason.field] || labels[reason.field] || "Application details")),
          ...(reason.field === "loan_tenure_months" ? [repaymentReason(c)] : [])))));
    } else if (flagged) {
      parts.push(el("p", t("The automated check didn’t identify a specific detail to show here.")));
    }
  }
  if (findings.length) {
    const records = findings.map(customerRecordCheck);
    if (!readOnly) {
      const pdf = wrap("a", "customer-document-link",
        el("span", t("Download correction letter")), el("span", "PDF", "customer-document-format"));
      pdf.href = `/lan/applicant/${c.id}/packet.pdf`;
      pdf.download = "";
      records[0].append(pdf);
    }
    parts.push(...records);
  }
  return parts.length ? wrap("section", "customer-explanation",
    el("h4", t(c.decision === "rejected" ? "Why was my loan declined?" : "Check your records")), ...parts) : null;
}

function applicationCard(c, openSections, readOnly = false) {
  const [title, next, tone] = customerStatus(c);
  const canUpdate = ["scored", "failed"].includes(c.status) && !c.online?.acceptance &&
    !["open", "documents_requested"].includes(c.dispute?.outcome);
  const supporting = [];
  const detailsFor = (name, body) => {
    const key = c.id + "/" + name;
    const section = details(t(name), body, openSections.has(key));
    section.dataset.sectionKey = key;
    return section;
  };
  if (c.result) {
    const explanation = customerExplanation(c, readOnly);
    if (explanation) supporting.push(explanation);
  }
  let composer = null;
  if (!readOnly && c.decision === "rejected" && (!c.dispute || ["open", "documents_requested"].includes(c.dispute.outcome))) {
    const key = c.id + "/dispute";
    const [label, value] = noteControl(key, c.dispute ? "Write a reply" : "What should the bank look at?");
    composer = wrap("div", "dispute-composer stack", label, wrap("div", "actions",
      button(t(c.dispute ? "Send reply" : "Send to the bank"), async () => {
        await api(`applicant/${c.id}/dispute`, { note: value() });
        noteDrafts.delete(key);
      })));
    if (!c.dispute) {
      const review = detailsFor("Ask the bank to review this", composer);
      review.classList.add("customer-review-action");
      supporting.push(review);
    }
  }
  if (canUpdate && !readOnly) supporting.push(button(t("Change my application"), () => {
    fillForm(c.inputs, c);
    customerSection("apply", true);
  }, true));
  if (c.result && !readOnly) {
    supporting.push(button(t("Test a different amount or repayment time"), () => whatIf(c), true));
  }
  const terms = onlineDetails(c, false, readOnly);
  return wrap("article", "customer-case stack case-" + tone,
    el("h3", t(title), "customer-status " + tone),
    el("p", t(next), "muted"), wrap("div", "meta customer-case-profile",
      el("strong", caseApplicantName(c) || t("Applicant")), el("span", c.reference, "mono muted")),
    ...(c.decision_note ? [el("p", c.decision_note, "note")] : []),
    ...disputeDetails(c.dispute, composer, "applicant"),
    ...(c.decision === "approved" ? terms.slice(2) : []),
    ...supporting,
    ...(terms.length || c.history.length ? [detailsFor("Application history and permissions",
      wrap("div", "stack", ...terms.slice(0, 2), ...history(c.history)))] : []));
}

function renderApplicantApplications() {
  const open = new Set(Array.from(applications.querySelectorAll("details[open][data-section-key]"),
    item => item.dataset.sectionKey));
  const cases = state.cases.filter(item => (item.online?.fixture || "meena") === draftFixture);
  applications.replaceChildren(el("h2", t("My applications")), ...(cases.length ?
    cases.map(c => applicationCard(c, open)) :
    [el("p", t("No applications for this profile yet."), "muted"),
      button(t("Start an application"), () => customerSection("apply", true))]));
}

function renderCustomerHelp() {
  const previousRequests = customerHelp.querySelectorAll(".consultation-row[open]");
  const expanded = new Set(Array.from(previousRequests, row => row.dataset.consultId));
  const requests = consultationList(state.consults || [], false, expanded);
  if (customerHelp.dataset.language !== language) {
    customerHelp.dataset.language = language;
    const actions = [
      ["Check a payment", "See payment activity or report a payment you don’t recognise.", openPayments],
      ["See savings and loan options", "Explore options for you or ask to speak with the bank.", openPrograms],
      ["Sign-in history", "See when someone signed in to your account.", openSignInHistory],
    ];
    customerHelp.replaceChildren(el("h2", t("Help & payments"), "customer-help-heading"),
      wrap("ul", "customer-help-items", ...actions.map(([title, description, open], index) => {
        const control = button("", open, true);
        const arrow = el("span", "›", "customer-help-arrow");
        arrow.setAttribute("aria-hidden", "true");
        const caption = el("span", t(description));
        caption.id = "customer-help-description-" + index;
        control.setAttribute("aria-label", t(title));
        control.setAttribute("aria-describedby", caption.id);
        control.append(wrap("span", "customer-help-copy", el("strong", t(title)), caption), arrow);
        return wrap("li", "", control);
      })), el("div", undefined, "customer-help-requests"));
  }
  customerHelp.querySelector(".customer-help-requests").replaceChildren(...requests);
}

function applicant() {
  if (!form) initApplicant();
  updateSubmit();
  if (customerNav.dataset.language !== language) {
    customerNav.dataset.language = language;
    customerNav.replaceChildren(...Object.entries(customerTabs).map(([page, name]) => {
      const tab = button(t(name), () => customerSection(page, true), true);
      tab.dataset.section = page;
      return tab;
    }));
  }
  renderApplicantApplications();
  renderCustomerHelp();
  const unavailable = $("customer-unavailable");
  if (unavailable) {
    unavailable.hidden = state.model_ready;
    unavailable.textContent = t("Applications are temporarily unavailable. Check back when the demo is ready.");
  }
  else editor.insertBefore(Object.assign(el("p", t("Applications are temporarily unavailable. Check back when the demo is ready."), "notice"),
    { id: "customer-unavailable", hidden: state.model_ready }), form);
  customerSection(customerPage);
}
