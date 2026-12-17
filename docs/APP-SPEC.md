# Spashta app spec: screens, flows and UI (v1, 17 Dec 14:40)

**Goal:** a working product a judge can use without us driving it. Every screen is backed by the live engine through the API. Nothing on screen is hard-coded, and the demo cache is only a fallback. People are **sample applicants** from a generated synthetic population of a few thousand. A judge can open any of them, or create a new one and edit any field, and the engine runs on it.

Sources: `docs/SCOPE.md` (flows, red lines), the v3.1 blueprint PDF (five pillars, disclosure levels, bank console, report card, swap the model), `docs/contracts/loans.md`. Where they differ, SCOPE wins.
- **Product structure** comes from v3.1.
- **Methods and copy rules** come from v6.1 and SCOPE: "Confirmed driver", never "Verified"; EN/TA only.

## 1. Product shape

Two surfaces on one engine, plus a stage view that links them.

| Surface | Who | Form factor | Purpose |
|---|---|---|---|
| **Customer app** | the person the decision is about | phone-sized (375 px), framed on desktop | Understand the decision, check the data, fix or contest it |
| **Bank console** | grievance officer, fraud analyst, model-risk/auditor | desktop, left sidebar | Explain any decision, work the grievance queue, audit models, verify the record |
| **Stage view** | judges, demo | split screen: customer app on the left, bank console on the right | The loop live: the customer contests, the ticket appears in the bank queue, the officer resolves it, the customer sees the update |

**Top bar, on every screen:**
- Spashta logo.
- Surface switch: Customer / Bank / Stage.
- Language: EN / தமிழ்.
- A persistent "Synthetic data" chip.
- In the bank console only, a role switch: Officer / Analyst / Auditor.

## 2. Screens

**Count:** 15 screens. 7 are customer screens (C1–C7) and 8 are bank screens (B1–B8). The stage view (S) is a layout of existing screens, not a new screen.

**Tiers:**
- **MUST:** C1, C2, C3, C4, C5, B1, B2, B3, B8, S.
- **SHOULD:** C6, C7, B5, B7.
- **COULD:** B4, B6.

### Customer app

**C1. My decisions (home)**
- An inbox of decision cards for the selected customer: loan application, offers, held payment. Each card shows the status chip (Not approved / Offers ready / Payment paused) and the date.
- A picker at the top: "Viewing as: sample applicant #A-01234", with search, random, and "New applicant".
- Tapping a card opens C2, C6 or C7.

**C2. Loan decision: "Why"**
- Outcome headline and the amount asked.
- Up to 3 reasons. Each is a plain sentence plus "about N% of the decision", with a Confirmed or greyed badge whose info sheet reads "the model used this; it does not mean the data is correct".
- If the sufficiency test fails: "This decision depends on many small factors."
- An error banner when an error suspect "matters": "This entry may be wrong. Your bank statement shows …" leads to C4.
- Two buttons at the bottom: "See what the model saw" (C3) and "What can I do" (C4).
- Applicants see ranges, never exact thresholds.

**C3. What the model saw: "Your data"**
- The exact record the model used, grouped by the 5 sources: credit history, income and work, bank statement, loan request, profile.
- Each group has a bar showing its share of the decision (group Shapley), and fields that look wrong carry a flag.
- A "Never used" list from the schema: gender, religion, caste, name.
- Sensitive fields (occupation, age, city tier, region) are shown as data but never as a reason.
- Each field has "Dispute this", which goes to C4 with that field pre-selected.

**C4. What can I do: fix or correct** (two tabs)
- **Correct an entry:**
  - Pick the entry; the engine pre-fills the corrected value from the statement evidence.
  - "Check with the model" re-scores the same model version, shows before and after, and writes a record.
  - If the outcome flips: "Would be approved if this entry is corrected."
- **Change my request:**
  - The one tested fix: at most 2 actionable fields, for example amount and tenure.
  - Sliders limited to the actionable fields.
  - Each "Check" is a live re-score, rate-limited to 5 per decision, with the counter shown. Results show the range only.
  - "Valid for this model version only."

**C5. Correction draft and contest**
- A preview of the pre-filled draft:
  - the entry and the evidence;
  - the effect of fixing it;
  - the route (lender, then bureau);
  - the clock (verify before showing exact days);
  - the ticket ID.
- Buttons: "Download PDF" and "Send to the bank's grievance desk".
- The second button creates a ticket in B3. It goes inside the app only and is never sent to a real bureau.
- After sending, a status timeline: Sent → Under review → Resolved, updated live from B3.

**C6. Offers: "Why this, not that"** (SHOULD)
- The eligible offers ranked by total cost of credit (the disclosed metric), each showing its cost over the tenor.
- Ineligible products show the rule that failed.
- A steering note when the platform's order departs from the disclosed metric: "The offer shown first costs ₹Y more than the cheapest you qualify for."
- Buttons: "Show me the cheapest I qualify for" and "Apply for B anyway".

**C7. Held payment** (SHOULD)
- Before verification: only "We paused this payment to protect you", with the amount and payee, and buttons "This was me" and "This wasn't me".
- "This was me" asks for a simulated OTP, then shows at most 2 plain reasons and "Payment released".
- "This wasn't me" shows "Blocked and reported" and the next steps.
- No reason is shown before verification, and region is never a reason.

### Bank console

**B1. Overview**
- KPI tiles for today: decisions, denials explained, % with a confirmed driver, error suspects that matter, open grievances, payments held, alerts.
- A recent-activity list where each row opens B2.
- A system strip: connected models, engine status, record chain intact.

**B2. Decision workbench** (the core bank screen)
- Search any decision or applicant ID, or "New applicant", which opens a form with every model input.
- "Explain" runs the live engine and shows:
  - **Header:** outcome, score and cut-off (log-odds), margin, model name and version hash, rows used, seconds.
  - **Group bars:** with the Owen split of the top 2 groups on expand.
  - **Reasons table:** φ, exact share, deletion Δ, 90% CI, bar (τ, P90), status.
  - **Sufficiency result.**
  - **Sensitive routing:** occupation and the others, "flagged for review".
  - **Error suspects:** the evidence status and the re-score.
  - **Tested fix.**
- A **disclosure toggle** switches between the Applicant, Officer and Auditor views of the same decision. The Applicant view renders exactly what C2 shows.
- "Edit and re-run": change any field and see the diff against the previous result.

**B3. Grievance queue**
- Tickets from C5, each with evidence attached: the entry, the statement lines, the re-score result, and the clock (days left).
- Actions:
  - "Accept correction": re-decide and write the record; C5's status updates.
  - "Ask for documents".
  - "Reject with reason".
- Filters: by error type and by days left.

**B4. Models** (COULD)
- Connected models, each with name, kind (loans / offers / fraud), adapter type (ONNX / HTTP), version hash, schema and cut-off.
- **Swap model:** point B2 at M3.
- **Compare versions:** the same applicant on M1 and M3, showing decision, influence shares and "applicant data changed: no".

**B5. Report card** (SHOULD)
The numbers slide, generated live from `loans/eval`:
- confirmed-driver pass rate;
- error-detection precision and recall on planted errors;
- rows and seconds per denial, p50 and p95;
- the M4 blind-test result, with misses shown;
- the SHAP/LIME benchmark, if built.

Each figure links to the script that made it.

**B6. Bias and proxy audit** (COULD, auditor role)
- The proxy test on M3 (occupation).
- The steering flip test across all applicants.
- The cohort view: median APR of the top offer by gender.
- Labelled as screens for review, never proof.

**B7. Fraud analyst queue** (SHOULD)
- Held payments, each with full reasons in the 5 behaviour groups against the customer's own last 30 days, the deletion test, and confirmed or greyed badges.
- The customer-facing preview shows the 2 reasons the customer will see.

**B8. Record**
- The hash-linked log: seq, time, flow, decision ID, model version, hash.
- "Verify chain" is green, or names the first bad record.
- "Replay" re-scores on the recorded model version and shows whether it matches.
- A tamper demo button copies the log and flips one byte in the copy, to show the check failing. It never touches the real log.

## 3. The judge path (3 minutes, no script needed)

1. **Stage view.** On the left, the customer app shows a loan that wasn't approved. Open C2: three reasons in Tamil, two confirmed, one greyed.
2. **C3:** a flagged field in credit history.
3. **C4:** "Check with the model" shows "would be approved if corrected".
4. **C5:** send the draft. On the right, the ticket appears in B3.
5. **B3:** "Accept correction". B8 shows the new record, the chain verifies, and replay matches.
6. **B2:** a judge types a new applicant, presses Explain, and gets the live result. Switch the disclosure toggle.
7. If time allows: C6 offers with the steering note, C7 held payment, and B5 numbers.

## 4. UI system

- **Stack:**
  - Static HTML, CSS and plain JS served by FastAPI under `app/ui/`. No build step, and fonts are bundled (Inter, plus Noto Sans Tamil).
  - Hash routing: `#/c/home`, `#/c/loan/:id`, `#/b/workbench/:id` and so on.
  - One `api.js`, and one render module per screen.
- **Look:**
  - Calm and plain. A white surface on light grey, one accent (deep teal), and status colours: green for confirmed, grey for greyed, amber for review, red for not approved.
  - Radius 12 px for cards and 8 px for controls. Body text 15–16 px, and Tamil gets 10% more line height.
  - No charts beyond horizontal bars, and no SHAP waterfall plots on customer screens.
- **Copy:**
  - Every user-facing string is a key in `app/copy/{common,loans,offers,fraud}.json` with `en` and `ta`, and numbers are filled by the engine.
  - A copy linter in tests fails on the banned words (fair, clean, verified, proves, guaranteed) in either language and on any missing Tamil key.
- **Roles:**
  - The API takes `role=applicant|officer|analyst|auditor` and strips fields server-side, so exact values never reach the customer app.
- **States:**
  - Every screen has loading, empty and error states.
  - The engine runs in about 1–3 s, with a progress line per step: "comparing with approved applicants…", "testing each reason…".
  - The demo cache serves a stored result if the engine fails, marked "cached".

## 5. API (FastAPI, `app/api/`)

| Method and path | Returns | Used by |
|---|---|---|
| `GET /api/applicants?query=&limit=` | a list of sample applicants | C1 picker, B2 search |
| `GET /api/applicants/{id}` / `POST /api/applicants` | one applicant / create a new one from a form | C3, B2 |
| `GET /api/customers/{id}/decisions` | loan, offers and payment decision cards | C1 |
| `POST /api/loans/explain {applicant_id or applicant, role}` | the contract decision object, filtered by role | C2, C3, B2 |
| `POST /api/loans/recheck {decision_id, changes}` | before/after re-score; rate-limited; writes a record | C4, B2 |
| `POST /api/loans/packet {decision_id}` | the draft packet (JSON) plus `GET …/packet.pdf` | C5 |
| `POST /api/grievances` / `GET /api/grievances` / `POST /api/grievances/{id}/resolve` | ticket lifecycle | C5, B3 |
| `POST /api/offers/rank {applicant_id}` | the ranked offers, steering flag, flip test | C6, B6 |
| `POST /api/fraud/explain {txn_id, role, verified}` | the paused message, or the reasons by role | C7, B7 |
| `GET /api/models`, `POST /api/models/compare` | the registry and the M1 vs M3 comparison | B4 |
| `GET /api/report` | the report card numbers | B5 |
| `GET /api/record`, `POST /api/record/verify`, `POST /api/record/{seq}/replay` | the log, verify and replay | B8 |
| `GET /api/events` (SSE) | live updates: ticket created or resolved | stage view |

## 6. What this needs from the other lanes

- **L-data (Codex 1):**
  - The synthetic population: about 5,000 applicants, each with an application, a bureau record and a statement summary.
  - The planted errors and their labels.
  - M1 as ONNX, a `refpool` split, and `load_split` / `get_applicant`.
  - **Blocking:** until this lands, the app runs on the contract mocks.
- **L-err (Codex 2):** `error_suspects`, `correction_packet` and `fix` filled on the decision dict, plus the recheck function.
- **R (Codex 1, then Codex 2):** `rank(applicant)`, which returns the offers, the steering flag and the flip test.
- **Fraud (Codex 1, phase 2):** the transaction generator, F1, and `explain(txn, role, verified)`.

## 7. Build order (UI lane)

1. API skeleton, role filter, copy loader and linter, record endpoints (B8). Runs on mocks.
2. C2, C3 and B2 on the live engine. They switch to M1 when L-data lands.
3. C4 recheck, C5 packet and B3 queue, with SSE and the stage view.
4. C1 and B1.
5. C6/B6 and C7/B7 when R and Fraud expose their functions.
6. B5, B4. Polish, Tamil review, the demo cache.
