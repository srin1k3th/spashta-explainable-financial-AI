# Final build (17 Dec 2026)

This **replaces SCOPE v6.2**. Three flows: **Loans** (the hero), **Recommendations**, **Fraud**. Each flow has its own engine, method and folder. They share only the app shell, the EN/TA copy system and the record. Languages: **English and Tamil only**. Credit-limit cuts and Hindi are cut.

Research behind it: `docs/research/notes-final-build/` and `docs/research/XAI for recommendations and fraud.md`. How to talk to the Temenos judge: `docs/Spashta-Temenos-context.pdf` (Part A). Check every cited figure against its primary source before it goes on a slide.

## 1. The product in one line

**Spashta answers the three questions Indian customers get no real answer to: "Why was I denied?", "Why was I offered this and not that?", "Why was my payment blocked?". Each answer is tested, says what to do next, and is in the customer's language.**

Pitch order: Loans first, at about 60% of demo time; then Recommendations and Fraud, at about 20% each.

## 2. Flow 1: Loans (hero). "A wrong entry caused this denial"

**Why it's the hero:**
- CIBIL logged about 22.9 lakh complaints in FY25, about 17.1 lakh of them traced to lenders' data.
- The RBI circular of Oct 2023 sets ₹100/day compensation after 30 days.
- Nobody links a specific report error to a specific denial by re-scoring the lender's model.

**Engine:** the v6.1 methods.
- Group Shapley over 5 data-source groups, against approved applicants near the cut-off.
- Confirmed-driver deletion test with a bootstrap interval and the τ threshold.
- Error re-scoring.

**MUST:**
1. **Synthetic data.** Application, bureau record and bank-statement summary. Planted bureau errors: a stale late payment, a loan closed but reported open, a wrong outstanding amount. Each is contradicted by the bank statement, with labels kept separately.
2. **Models.** M1, "Bank X", a black box. M4, C's secret blind model.
3. **Reasons.** Up to 3, with influence share rounded to 10%. Each is a Confirmed driver or greyed. Badge copy: "the model used this; it does not mean the data is correct".
4. **Error detector.** Cross-check bureau against statement, re-score with the plausible corrected value (FOIR re-derived), and rank by "matters". Result: "Would be approved if this entry is corrected."
5. **Correction packet.** A pre-filled dispute draft: the entry, the evidence, the effect of fixing it, the route (lender, then bureau), and the RBI clock (21 + 9 days; verify). Shown as a draft. Never submitted to a real bureau.
6. **One tested fix.** At most 2 actionable fields; "valid for this model version only".
7. **Numbers.** Error-detection precision and recall on planted errors; confirmed-driver pass rate; latency; blind test on M4, **with misses shown**.

**SHOULD:**
- The proxy test on M3 (a screen, never proof).
- Owen values for the top 2 groups.
- Farida, the honest "no error found" case.

**Persona:** Meena (synthetic applicant).

## 3. Flow 2: Recommendations. "Why this offer and not that one?"

**Why:** the Digital Lending Directions 2025 (binding) require multi-lender apps to show all matching offers, ranked by a **pre-disclosed metric**. That gives us a checkable standard: is the ranking really what was disclosed?

**Engine (its own; simpler and transparent):**
1. **Eligibility.** Hard rules per product (gold loan, personal loan, Mudra-type MSME loan, credit card). Ineligible → show the failed rule.
2. **Suitability.** Profile rules ("not suitable for: …") → show the rule.
3. **Disclosed ranking.** Rank eligible offers by the disclosed metric (default: **total cost of credit** over the requested tenor, from APR, fees and tenor). The explanation of "why A above B" is arithmetic the customer can check: "B costs ₹X more over 24 months."
4. **Steering check.** The platform's *actual* ranker (fixture R3: a scorer that quietly adds +0.9 to the higher-APR gold loan for home-based applicants) is compared against the disclosed ranking.
   - **Flag** when the shown order departs from the disclosed metric, with the cost to the customer: "The offer shown first costs ₹Y more than the cheapest you qualify for."
   - **Flip test:** change only occupation type, re-rank, and report whether the top offer changes.
5. **Customer actions:** "Show me the cheapest offer I qualify for", and "Apply for B anyway".

**MUST:** items 1–4 for the 4 products, plus one flip test.

**SHOULD:** a cohort view for auditors (median APR of the top offer by gender, among applicants with matched eligibility).

**Persona:** Selvi Arumugam, a home-based baker in Coimbatore. R3 ranks a gold loan at a higher APR first, ahead of the MSME loan she asked about.

**Red lines:**
- Never say steering is "proven". Say "the ranking departs from the disclosed metric".
- The mortgage-steering settlements (Countrywide 2011, Wells Fargo 2012) are background only: they did not involve algorithms. Say so.

## 4. Flow 3: Fraud. "Why was my payment blocked?"

**Why:**
- UPI fraud in FY25: about 12.6 lakh incidents and ₹981 crore (verify).
- RBI's 2017 customer-liability circular: zero liability if the customer reports within 3 working days; limited liability for 4–7 days (verify).
- Blocked genuine payments are the daily pain; frauds that get through are the costly one.

**Engine (its own):**
1. **Synthetic UPI/card transactions.** Our own generator, in the style of the Sparkov simulator: per-user habits (usual amounts, payees, hours, device, city) and planted fraud patterns (a new payee plus a large amount, a burst of transactions, a new device plus a new city, a late-night first transfer).
2. **Model F1.** A gradient-boosted classifier with class weighting (no SMOTE). **F3:** F1 plus a planted penalty for region R4, for the bias screen.
3. **Reasons.** Attribution grouped into **5 behaviour groups**: amount vs habit, payee, device, location, timing and velocity. The reference is the customer's own last 30 days. Each reason says what was unusual: "₹48,000 to a payee you've never paid; your usual is under ₹5,000."
4. **Two audiences:**
   - **Customer:** before verification, only "we paused this payment to protect you". After "This was me" plus OTP (simulated), up to 2 plain reasons and a release.
   - **Analyst console:** full reasons, scores and the deletion test (does removing a reason drop the score below the threshold?).
   - Never reveal detection logic before verification: it would teach fraudsters what to avoid.
5. **"This wasn't me" path:** a report draft and the liability clock (3 days for zero liability; verify), plus a record entry.
6. **Numbers:** precision and recall at the threshold, false-positive rate on genuine transactions, share of blocks with at least one confirmed reason, and whether the region screen fires on F3.

**MUST:** items 1–5.

**SHOULD:** the region-bias screen on F3, and a confirmed/greyed badge in the analyst console.

**Persona:** Irfan Qureshi, a vegetable trader in Hyderabad. His genuine ₹48,000 transfer to a new wholesale supplier is blocked.

**Red lines:**
- No real UPI or NPCI integration; every transaction is synthetic.
- Never call the model "fair". Region is never shown as a reason.

## 5. Shared pieces (thin, built once)

- **App shell:** home page with three doors (Loan / Offers / Payment), the applicant view and the analyst view, and an EN/TA toggle.
- **Copy:** one key-based EN/TA file per flow. The Tamil is reviewed by a native speaker. The comprehension check covers one screen per flow.
- **Record:** an append-only, hash-linked log that all three flows write to. Fields: flow, model-version hash, inputs, outputs, tests.
- **Demo cache:** each persona's full run is saved so the demo works offline.

## 6. Agents and lanes

Flows don't share engine code, so they can be built fully in parallel. **One owner per folder; nobody edits another lane's folder.**

| Lane | Agent | Owns |
|---|---|---|
| L-core | Claude Code (A) | Loans engine: reasons, confirmed-driver test, record |
| L-data | Codex 1 | Loans data with planted errors; M1/M4 |
| L-err | Codex 2 | Loans error detector, re-score, correction packet, fix, numbers |
| R | Codex 3 | Recommendations: products, eligibility, disclosed ranking, R3, steering check |
| F-data | Codex 4 | Fraud generator and F1/F3 |
| F-xai | Codex 5 | Fraud reasons, customer/analyst split, "This wasn't me" path, numbers |
| UI | Codex 6 | App shell, three flows' screens, EN/TA copy wiring, demo cache |
| Review | Any spare agent | P20-style cross-review every 3 hours; red-line check on all copy |

With fewer agents, merge R into UI and F-data into F-xai. **Today (3 agents):** phase 1 (H0–H10, the app core): Claude Code = L-core; Codex 1 = L-data, then the Recommendations MUST engine; Codex 2 = L-err, with the readable rule trace. Phase 2 (H10–H17): Claude Code = UI (the overall app); Codex 1 = Fraud (F-data, then F-xai); Codex 2 = owns Recommendations to green, then Loans numbers, the proxy test on M3, the model-change comparison, the policy-rule check, the cohort view, and a SHAP/LIME benchmark as a stretch. Details in `AGENTS.md` §5. Breaks every 2 hours and the Build Brief/Report rules (AGENTS.md §4) still apply.

## 7. Hour plan (H0 = 10:30 on 17 Dec; submit by 10:30 on 18 Dec)

| By | Gate |
|---|---|
| H2 (12:30) | Loans and Recommendations contracts frozen: inputs, decision object, explanation object. (Fraud's contract is frozen at H10, when it starts) |
| H6 (16:30) | Loans data and M1. Loans reasons working on Meena. Recommendations products and eligibility |
| H10 (20:30) | **App core done. Loans engine green:** reasons, test, error re-score, correction packet. Recommendations ranking and steering flag working. The app and Fraud start now |
| H13 (23:30) | App shell with Loans screens, EN/TA. **Recommendations green.** Fraud data and F1 |
| H16 (02:30) | **Loans and Recommendations green and cached in the app, EN + TA.** Their MUST features frozen. Fraud reasons and customer/analyst split working |
| H17 (03:30) | **Fraud green and cached**, or cut (it is first in the cut order) |
| H18 (04:30) | Numbers measured for every flow that's green; blind test on M4; SHOULD items only if green |
| H20 (06:30) | Backup video recorded (≤3 min); deck on the organisers' template |
| H22 (08:30) | Two timed rehearsals with a harsh-judge pass; code freeze |
| H24 (10:30) | Submit the prototype, deck and video |

**Cut order if late:** Fraud SHOULD items, then Recommendations SHOULD items, then Loans SHOULD items, then Fraud's "This wasn't me" path. **Loans MUST is never cut.**

## 8. Pitch spine (90 seconds)

"Three moments when a financial system says no and won't say why.

Meena was denied a loan. The reason given, repayment history, is real: our test confirms the model used it. But the late payment behind it never happened; her bank statement shows the EMI was paid. Re-score with the corrected entry and she's approved. We hand her the correction, with RBI's 30-day clock on it.

Selvi was shown a gold loan first. The app is supposed to rank offers by a disclosed metric, but the gold loan costs ₹Y more than the business loan she qualified for. We show her the cheapest option and flag the ranking.

Irfan's ₹48,000 payment to a new supplier was blocked. After he confirms it was him, we tell him why, in Tamil, and release it. The analyst sees the full, tested reasons.

Explanation tools exist; Temenos has shipped them since 2019. What's missing is a tested answer the customer can act on. Synthetic data, built in 24 hours, and here's what it caught and what it missed."

## 9. Do not claim

- "First explainable AI", "fair", "proves bias", or "legally required".
- Any integration with a bureau, NPCI or a bank, or any pilot or partner.
- That Temenos or anyone else "can't" do something.
- Any figure marked "verify" until it has been checked.
