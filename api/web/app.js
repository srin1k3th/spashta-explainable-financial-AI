const translations = {
  en: {
    syntheticMode: "Meena’s case", bankMode: "Simulated bank", lendingProfile: "LendingClub-trained simulator · Test application",
    bankResponse: "Bank response", bankYes: "Yes", bankNo: "No", bankLearned: "Spashta model predicted",
    bankAgreement: "Agreement on held-out test applications", bankQueries: "Live bank requests", bankOffline: "The simulated bank did not return a decision.",
    bankExplanation: "What changed the bank’s answer", bankNoChange: "What the tests showed",
    bankDetails: "Test details", originalCase: "Original application", testedCase: "Bank-confirmed alternative",
    principalLabel: "Principal per month", principalNote: "Principal per month is the loan amount divided by the term. Actual payments include interest and any fees.",
    stillNo: "Changes that still got No", bankNext: "What to do next", applyTested: "Try these inputs", modulesMonths: "months",
    lendingInputs: "Edit bank application", fico: "FICO score", annualUSD: "Annual income (USD)",
    dti: "Debt-to-income ratio (%)", loanUSD: "Requested loan (USD)", reset: "Reset example", json: "Decision JSON",
    lendingNote: "Send a test application to the separately running simulated bank. The bank responds with Yes or No.",
    profile: "Meena · Synthetic applicant", title: "Loan decision review",
    try: "Try different credit inputs", credit: "Credit score", income: "Monthly income (₹)", debt: "Monthly debt payments (₹)",
    loan: "Requested loan (₹)", tenure: "Loan term (months)", days: "Days past due", assess: "Assess test application",
    restore: "Return to Meena’s case", synthetic: "Synthetic test application", explanation: "What drove the result",
    plan: "Tested improvement plan", llm: "Local AI selected the wording from tested results.",
    template: "Standard explanation from tested results.", explaining: "Preparing the explanation…",
    reason: "Late payment on your credit report", correction: "If the record is corrected",
    supported: "Your bank statement shows on-time payments for the same loan. The credit report may need a correction.",
    missing: "We could not find enough matching payment evidence. A reviewer can check the record.",
    threshold_passed: "The corrected entry would pass the model’s threshold. The lender still needs to review the correction.",
    threshold_still_failed: "The corrected entry would still fall short of the model’s threshold.",
    policy_review_required: "The corrected entry would pass the model’s threshold. A separate lending rule still requires review.",
    noOutcome: "A re-score is available when there is enough evidence to propose a correction.",
    request: "Request a correction", reviewer: "Reviewer", replay: "Replay recorded decision",
    ticket: "Correction request", loading: "Loading the decision…", failed: "The request could not be completed. Try again.",
    matches: "Replay matches the recorded result.", differs: "Replay differs from the recorded result.",
    original: "Original risk score", corrected: "Corrected risk score", payments: "Matched statement entries",
    version: "Scorer version", hash: "Audit hash",
  },
  ta: {
    syntheticMode: "மீனாவின் விண்ணப்பம்", bankMode: "மாதிரி வங்கி", lendingProfile: "LendingClub தரவில் பயிற்சி பெற்ற மாதிரி வங்கி",
    bankResponse: "வங்கியின் பதில்", bankYes: "ஆம்", bankNo: "இல்லை", bankLearned: "Spashta மாதிரியின் கணிப்பு",
    bankAgreement: "பயிற்சியில் பயன்படுத்தாத விண்ணப்பங்களில் பொருத்தம்", bankQueries: "வங்கிக்கு அனுப்பிய கோரிக்கைகள்", bankOffline: "மாதிரி வங்கியிடமிருந்து முடிவு கிடைக்கவில்லை.",
    bankExplanation: "வங்கியின் பதிலை மாற்றியது எது?", bankNoChange: "சோதனை முடிவுகள்",
    bankDetails: "சோதனை விவரங்கள்", originalCase: "அசல் விண்ணப்பம்", testedCase: "வங்கி ஆம் என்ற மாற்று",
    principalLabel: "மாதத்திற்கு அசல் தொகை", principalNote: "இது கடன் தொகையைக் கால அளவால் வகுத்த மதிப்பு. உண்மையான தவணையில் வட்டியும் கட்டணங்களும் சேரும்.",
    stillNo: "இல்லை என்ற பதில் கிடைத்த மாற்றங்கள்", bankNext: "அடுத்து என்ன செய்யலாம்", applyTested: "இந்த விவரங்களைச் சோதியுங்கள்", modulesMonths: "மாதங்கள்",
    lendingInputs: "வங்கி விண்ணப்ப விவரங்களைத் திருத்து", fico: "FICO மதிப்பெண்", annualUSD: "ஆண்டு வருமானம் (USD)",
    dti: "கடன்-வருமான விகிதம் (%)", loanUSD: "கோரும் கடன் (USD)", reset: "மாதிரியை மீட்டமை", json: "முடிவின் JSON",
    lendingNote: "தனி மாதிரி வங்கிக்கு சோதனை விண்ணப்பம் அனுப்பப்படுகிறது. வங்கி ஆம் அல்லது இல்லை என்று பதிலளிக்கும்.",
    profile: "மீனா · மாதிரி விண்ணப்பதாரர்", title: "கடன் முடிவு மறுஆய்வு",
    try: "வேறு கடன் விவரங்களைச் சோதியுங்கள்", credit: "கடன் மதிப்பெண்", income: "மாத வருமானம் (₹)", debt: "மாதக் கடன் செலுத்தல் (₹)",
    loan: "கோரும் கடன் தொகை (₹)", tenure: "கடன் காலம் (மாதங்கள்)", days: "தாமத நாட்கள்", assess: "மாதிரி விண்ணப்பத்தை மதிப்பிடு",
    restore: "மீனாவின் விண்ணப்பத்திற்குத் திரும்பு", synthetic: "மாதிரி சோதனை விண்ணப்பம்", explanation: "முடிவைப் பாதித்த காரணங்கள்",
    plan: "சோதித்த மேம்பாட்டு வழிகள்", llm: "சோதனை முடிவுகளின் அடிப்படையில் உள்ளூர் AI உரையைத் தேர்ந்தெடுத்தது.",
    template: "சோதனை முடிவுகளின் அடிப்படையிலான விளக்கம்.", explaining: "விளக்கம் தயாராகிறது…",
    reason: "கடன் அறிக்கையில் தாமதமான தவணை", correction: "பதிவைத் திருத்தினால்",
    supported: "அதே கடனுக்கான தவணைகள் காலத்தில் செலுத்தப்பட்டதை வங்கி அறிக்கை காட்டுகிறது. கடன் பதிவைத் திருத்த வேண்டியிருக்கலாம்.",
    missing: "பொருந்தும் தவணை ஆதாரம் போதுமானதாக இல்லை. அதிகாரி பதிவை ஆய்வு செய்யலாம்.",
    threshold_passed: "திருத்தப்பட்ட பதிவு மாதிரியின் வரம்பைக் கடக்கும். திருத்தத்தைக் கடன் வழங்குநர் ஆய்வு செய்ய வேண்டும்.",
    threshold_still_failed: "திருத்தப்பட்ட பதிவும் மாதிரியின் வரம்பைக் கடக்காது.",
    policy_review_required: "திருத்தப்பட்ட பதிவு மாதிரியின் வரம்பைக் கடக்கும். கடன் விதியின்படி ஆய்வு தேவை.",
    noOutcome: "திருத்தத்தைப் பரிந்துரைக்கப் போதிய ஆதாரம் கிடைத்தால் மதிப்பெண்ணை மீண்டும் கணக்கிடலாம்.",
    request: "திருத்தத்தைக் கோருங்கள்", reviewer: "அதிகாரி பார்வை", replay: "பதிவு செய்த முடிவை மீண்டும் கணக்கிடுங்கள்",
    ticket: "திருத்தக் கோரிக்கை", loading: "முடிவு ஏற்றப்படுகிறது…", failed: "கோரிக்கையை நிறைவேற்ற முடியவில்லை. மீண்டும் முயலுங்கள்.",
    matches: "மீண்டும் கணக்கிட்ட முடிவு பதிவுடன் பொருந்துகிறது.", differs: "மீண்டும் கணக்கிட்ட முடிவு பதிவிலிருந்து மாறுபடுகிறது.",
    original: "முந்தைய இடர் மதிப்பெண்", corrected: "திருத்திய இடர் மதிப்பெண்", payments: "பொருந்திய வங்கிப் பதிவுகள்",
    version: "மாதிரி பதிப்பு", hash: "பதிவின் ஹாஷ்",
  },
};

const byId = (id) => document.getElementById(id);
const lendingClub = new URLSearchParams(location.search).get("model") === "lendingclub";
byId(lendingClub ? "lendingclub-mode" : "synthetic-mode").setAttribute("aria-current", "page");
byId("synthetic-inputs").hidden = lendingClub;
byId("lendingclub-inputs").hidden = !lendingClub;
const state = { language: "en", decision: null, ticket: null, replay: null, status: "loading", busy: false, demo: true, explanation: null, explaining: false };

function addDetail(list, label, value) {
  const term = document.createElement("dt");
  const description = document.createElement("dd");
  term.textContent = label;
  description.textContent = value;
  list.append(term, description);
}

function render() {
  const copy = translations[state.language];
  document.documentElement.lang = state.language;
  byId("language").textContent = state.language === "en" ? "தமிழ்" : "English";
  byId("language").lang = state.language === "en" ? "ta" : "en";
  document.querySelectorAll("[data-copy]").forEach((node) => {
    node.textContent = copy[node.dataset.copy];
  });
  document.querySelector("[data-copy=profile]").textContent = lendingClub ? copy.lendingProfile : (state.demo ? copy.profile : copy.synthetic);
  byId("decision-json").hidden = !state.decision;
  const decisionJSON = state.decision ? {inputs: state.decision.lendingclub_inputs, ...state.decision.assessment} : null;
  byId("decision-json-body").textContent = decisionJSON ? JSON.stringify(decisionJSON, null, 2) : "";
  byId("status").textContent = copy[state.status] ?? "";
  byId("decision").hidden = lendingClub || !state.decision || !state.demo;
  byId("lendingclub-assess").disabled = state.busy;
  byId("lendingclub-reset").disabled = state.busy;
  byId("assess").disabled = state.busy;
  byId("restore").disabled = state.busy;
  byId("explanation").hidden = !state.decision;
  const bank = state.decision?.assessment.bank;
  byId("explanation-title").textContent = lendingClub
    ? (bank?.findings.minimal_yes_scenarios.length ? copy.bankExplanation : copy.bankNoChange)
    : copy.explanation;
  const explanation = state.explanation ?? state.decision?.initial_explanations?.[state.language];
  byId("bank-result").hidden = !bank;
  if (bank) {
    byId("bank-answer").textContent = bank.bank_reply === "yes" ? copy.bankYes : copy.bankNo;
    byId("bank-surrogate").textContent = `${copy.bankLearned} ${bank.surrogate_prediction === "yes" ? copy.bankYes : copy.bankNo}`;
    byId("bank-agreement").textContent = `${copy.bankAgreement} ${bank.holdout_matches}/${bank.holdout_queries}`;
    byId("bank-queries").textContent = `${copy.bankQueries} ${bank.live_bank_requests}`;
  }
  renderBankComparison(bank?.findings, copy);
  byId("summary").textContent = explanation?.summary ?? (state.explaining ? copy.explaining : "");
  renderList("reasons", explanation?.reasons ?? []);
  renderList("still-no", explanation?.still_no ?? []);
  byId("still-no-section").hidden = !explanation?.still_no?.length;
  renderList("plan", explanation?.improvement_plan ?? []);
  byId("plan-heading").textContent = lendingClub ? copy.bankNext : copy.plan;
  byId("plan-section").hidden = !explanation?.improvement_plan.length;
  byId("bank-source").textContent = lendingClub ? (copy[state.explanation?.source] ?? "") : "";
  byId("source").textContent = lendingClub ? "" : (copy[state.explanation?.source] ?? "");
  byId("reviewer").hidden = !state.ticket;
  byId("request").disabled = state.busy || Boolean(state.ticket);
  byId("replay").disabled = state.busy;
  if (state.decision) {
    byId("evidence").textContent = state.decision.corrected_score_bps === undefined ? copy.missing : copy.supported;
    byId("outcome").textContent = copy[state.decision.conditional_result] ?? copy.noOutcome;
  }
  byId("ticket").textContent = state.ticket ? `${copy.ticket} · ${state.ticket.ticket}` : "";
  if (state.replay) {
    byId("replay-result").textContent = state.replay.matches ? copy.matches : copy.differs;
    const list = byId("details");
    const result = state.replay.result;
    list.replaceChildren();
    addDetail(list, copy.original, `${result.original_score_bps / 100}%`);
    if (result.corrected_score_bps !== undefined) {
      addDetail(list, copy.corrected, `${result.corrected_score_bps / 100}%`);
    }
    addDetail(list, copy.payments, result.matched_payment_ids.join(", ") || "—");
    addDetail(list, copy.version, result.model_version);
    addDetail(list, copy.hash, state.ticket.audit_hash);
  }
}

function renderBankComparison(findings, copy) {
  const best = findings?.minimal_yes_scenarios?.[0];
  byId("bank-comparison").hidden = !best;
  byId("bank-apply").hidden = !best;
  byId("principal-note").hidden = !findings?.monthly_principal_only;
  if (!best) return;

  const original = findings.original_application;
  const before = byId("original-values");
  const after = byId("tested-values");
  before.replaceChildren();
  after.replaceChildren();
  const locale = state.language === "ta" ? "ta-IN" : "en-US";
  const usd = new Intl.NumberFormat(locale, {style: "currency", currency: "USD", maximumFractionDigits: 2});
  const format = (key, value) => {
    if (key === "loan_amount_usd") return usd.format(value);
    if (key === "dti_percent") return `${value}%`;
    return `${value} ${copy.modulesMonths}`;
  };
  for (const [key, label] of [["term_months", copy.tenure], ["loan_amount_usd", copy.loanUSD], ["dti_percent", copy.dti]]) {
    if (best[key] === undefined) continue;
    addDetail(before, label, format(key, original[key]));
    addDetail(after, label, format(key, best[key]));
  }
  const principal = findings.monthly_principal_only;
  if (principal) {
    addDetail(before, copy.principalLabel, usd.format(principal.before_cents / 100));
    addDetail(after, copy.principalLabel, usd.format(principal.after_cents / 100));
  }
}

function renderList(id, items) {
  byId(id).replaceChildren(...items.map((text) => {
    const item = document.createElement("li");
    item.textContent = text;
    return item;
  }));
}

let explanationRun = 0;
async function loadExplanation() {
  const run = ++explanationRun;
  state.explanation = null;
  state.explaining = true;
  render();
  try {
    const response = await fetch("/api/loans/explain", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: state.decision.explanation_token, language: state.language }),
    });
    if (!response.ok) throw new Error("Explanation failed");
    const result = await response.json();
    if (run === explanationRun) state.explanation = result;
  } catch {
    if (run === explanationRun) state.status = "failed";
  } finally {
    if (run === explanationRun) {
      state.explaining = false;
      render();
    }
  }
}

async function load(path, key, method = "GET", data) {
  state.busy = true;
  state.status = "loading";
  render();
  try {
    const request = { method };
    if (data) {
      request.headers = { "Content-Type": "application/json" };
      request.body = JSON.stringify(data);
    }
    const response = await fetch(path, request);
    if (!response.ok) {
      state.status = lendingClub && (response.status === 502 || response.status === 503) ? "bankOffline" : "failed";
      return;
    }
    state[key] = await response.json();
    if (key === "decision" && lendingClub && state.demo) {
      for (const [name, value] of Object.entries(state.decision.lendingclub_inputs)) {
        byId("lendingclub-application").elements.namedItem(name).value = value;
      }
    }
    state.status = "";
    if (key === "decision") loadExplanation();
  } catch {
    state.status = "failed";
  } finally {
    state.busy = false;
    render();
  }
}

byId("language").addEventListener("click", () => {
  state.language = state.language === "en" ? "ta" : "en";
  if (state.decision) loadExplanation();
  else render();
});
byId("request").addEventListener("click", () => load("/api/demo/grievance", "ticket", "POST"));
byId("replay").addEventListener("click", () => {
  load(`/api/tickets/${encodeURIComponent(state.ticket.ticket)}/replay`, "replay");
});
function assess(demo, data) {
  explanationRun++;
  Object.assign(state, { demo, decision: null, explanation: null, ticket: null, replay: null });
  if (demo) load(lendingClub ? "/api/lendingclub/demo" : "/api/demo", "decision");
  else load(lendingClub ? "/api/lendingclub/assess" : "/api/loans/assess", "decision", "POST", data);
}
function submitAssessment(event) {
  event.preventDefault();
  const data = Object.fromEntries(Array.from(new FormData(event.currentTarget), ([name, value]) => [name, Number(value)]));
  assess(false, data);
}
byId("application").addEventListener("submit", submitAssessment);
byId("lendingclub-application").addEventListener("submit", submitAssessment);
byId("lendingclub-reset").addEventListener("click", () => assess(true));
byId("bank-apply").addEventListener("click", () => {
  const evidence = state.decision.assessment.bank.findings;
  const scenario = evidence.minimal_yes_scenarios[0];
  const form = byId("lendingclub-application");
  for (const [key, value] of Object.entries(evidence.original_application)) {
    form.elements.namedItem(key).value = scenario[key] ?? value;
  }
  byId("lendingclub-inputs").open = true;
  byId("lendingclub-assess").focus();
});
byId("restore").addEventListener("click", () => assess(true));
assess(true);
