# Proposals: noted, not approved

**Agents: don't build anything in this file unless your human says "go" for that item.** P-1 and P-2 are now assigned to Codex 2 (see `AGENTS.md` §5); P-3 is not approved. Each proposal lists how it fits, what it costs, and a recommended default. Scope stays as in `docs/SCOPE.md` until a human moves an item there.

---

## P-1. Model-change comparison: "the decision changed, but the applicant didn't"

> **Assigned (17 Dec):** Codex 2, phase-2 queue item 4, as a Loans SHOULD (`loans/bias/`).

**The idea:** run the same applicant through two model versions and show both explanations side by side to the auditor. When the decision flips while the applicant's data is identical, flag it.

Mock-up (values illustrative):

| Meena, synthetic applicant | Model v1 | Model v2 |
|---|---|---|
| Decision | Approved | Declined |
| Estimated default probability | 14.2% | 23.8% |
| Repayment burden influence | 32% | 29% |
| Late payment influence | 21% | 37% |
| Occupation influence | 2% | 19% |
| Applicant data changed | No | No |

> **Decision changed after model update.** The applicant's information is identical. The newer model is more sensitive to occupation. Review recommended.

**It answers three questions:**
1. Why did the original decision happen?
2. Why did the new one happen?
3. Why did it change when the applicant did nothing differently?

**Why it's worth considering:** it brings explainability into **model change management**, a real concern for banks and for a platform vendor's judge.

**How it fits:**
- It reuses the Loans engine twice.
- **M1 → M3 is a ready-made v1 → v2:** M3 is M1 plus a planted occupation penalty, already a Loans SHOULD.
- The record already stores the model-version hash, so both runs can be replayed.
- In Recommendations, R1 vs R3 is the same comparison for rankings.

**Red lines:**
- Occupation influence is shown **only in the auditor view**, never as an applicant reason.
- Say "more sensitive to occupation; review recommended". Never "biased" or "proves".
- Applicants see influence rounded to 10%; auditors see exact values.

**Cost:** about 1–1.5 h (L-core for the diff object, UI for the side-by-side view), once Loans is green.

**Recommended default:** make it the **first Loans SHOULD after H10**. It's a cheap upgrade that presents the M3 proxy test as model change management.

---

## P-2. Readable rule trace for the evidence behind a correction

> **Assigned (17 Dec):** the rule-trace format and the five test cases are part of Codex 2's L-err MUST work. The policy-rule check is phase-2 queue item 5 (SHOULD).

**The idea:** two tracks, joined by input field.
- **Model drivers:** the existing Loans engine. Group Shapley with near-cut-off references, Confirmed or inconclusive drivers, influence shares and proxy flags. Sensitive findings go to reviewers.
- **Evidence rules:** readable, versioned rules with source references. Example: "an on-time debit to **the same loan** in the month the bureau shows late". Output:
  - **supports** the proposed correction;
  - **missing evidence**;
  - **conflicting evidence → review**.

  Continuous values are shown in readable bands.

**Then an evidence-backed what-if:**
1. Only when the evidence supports a correction, recompute the derived inputs (FOIR).
2. Re-score on the **original model version** through the counted adapter, and compare before and after.
3. **Re-check policy rules before stating an outcome.** If the model's threshold flips but a policy rule still blocks, never say "would be approved".
4. Save the decision, rule trace, evidence references and re-score to the record.

**Two audiences:**
- **Applicant (English/Tamil):** tested reasons, the disputed record, any conditional outcome, and "submit a correction request" or "contest".
- **Officer or auditor:** exact scores, rule evidence and flags; resolve the grievance and replay the recorded model version.

**How it fits:**
- This is mostly a sharper format for what L-err already builds (the bureau-vs-statement cross-check and the correction packet).
- The policy-rule check is genuinely new, and it prevents a wrong "would be approved".

**Proposed test cases (add to `docs/TESTS.md` if approved):**
- An on-time payment that matches a *different* loan is not evidence.
- Missing evidence → review, with no what-if shown.
- The model's threshold flips while policy still blocks → no "approved" wording.
- Adapter parity (ONNX vs batch scorer gives the same scores) and query counts logged.
- The audit replay reproduces the decision after a restart.

**Naming caution:** inside the team it's "Logical Glue-inspired". On slides and in front of the Temenos judge, call it a "readable rule trace". Don't imply it resembles or competes with their product (see `docs/Spashta-Temenos-context.pdf`, A6).

**Cost:**
- Rule trace and test cases: about 1–2 h for L-err.
- Policy-rule layer: about 1 h. It needs a small set of fixture policy rules, for example a minimum income or no write-off in the last 24 months.

**Recommended default:**
- Adopt the **rule-trace format and the five test cases** into L-err's MUST work now. They make the hero flow more defensible.
- Add the policy-rule layer only if Loans is on track at H6.

---

## P-3. Technical stack: Go `net/http` + vanilla JS + SQLite

**The idea:**
- a Go server;
- an ONNX Runtime or batch HTTP scorer behind a counted adapter;
- Python only for offline fixture training and export;
- SQLite for decisions and grievances, with hash-chained JSON audit records;
- versioned models, schemas and rules.

**Conflict:** `AGENTS.md` §4.4 fixes the stack as Python 3.11 + FastAPI. Every lane is planning against it. Switching mid-event costs setup time across 7 lanes, and the attribution, gate and re-score code is far easier in numpy.

**Recommended default:**
- **Keep Python/FastAPI.**
- Adopt only the parts that cost nothing:
  - **SQLite** (Python's built-in `sqlite3`) as the store behind the hash-chained record;
  - **versioned** models, schemas and rules, each with a hash in the record.
