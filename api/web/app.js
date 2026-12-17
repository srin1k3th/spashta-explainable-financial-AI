const translations = {
  en: {
    profile: "Meena · Synthetic applicant", title: "Loan decision review",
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
    profile: "மீனா · மாதிரி விண்ணப்பதாரர்", title: "கடன் முடிவு மறுஆய்வு",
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
const state = { language: "en", decision: null, ticket: null, replay: null, status: "loading", busy: false };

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
  byId("status").textContent = copy[state.status] ?? "";
  byId("decision").hidden = !state.decision;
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

async function load(path, key, method = "GET") {
  state.busy = true;
  state.status = "loading";
  render();
  try {
    const response = await fetch(path, { method });
    if (!response.ok) throw new Error("Request failed");
    state[key] = await response.json();
    state.status = "";
  } catch {
    state.status = "failed";
  } finally {
    state.busy = false;
    render();
  }
}

byId("language").addEventListener("click", () => {
  state.language = state.language === "en" ? "ta" : "en";
  render();
});
byId("request").addEventListener("click", () => load("/api/demo/grievance", "ticket", "POST"));
byId("replay").addEventListener("click", () => {
  load(`/api/tickets/${encodeURIComponent(state.ticket.ticket)}/replay`, "replay");
});
load("/api/demo", "decision");
