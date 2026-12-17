# Scope v6.2: one engine, four financial decisions

Overrides `BLUEPRINT.md` (v6.1) §6 (scope) and §7.2 (hour plan). Every method, number and red line in v6.1 still stands. Research behind this file: `docs/research/XAI for recommendations and fraud.md`.

## 1. Targets

| Order | Domain | The user's question | Deadline |
|---|---|---|---|
| D1 | **Credit decision** (loan approve or deny) | "Why was I denied?" | **Green and cached by H10** |
| D2 | **Product recommendation** (which loan or card is offered) | "Why was I offered A and not B?" | **Green and cached by H10** |
| D3 | **Fraud detection** (UPI or card payment blocked) | "Why was my payment blocked?" | H11–H16 |
| D4 | **Risk assessment** (existing customer flagged at-risk; credit line cut) | "Why was my limit cut?" | H13–H17 |

**Cut order if late:** D4, then D3. D1 and D2 are never cut. Blind test: credit only, as in v6.1.

**The pitch line:** *"Spashta doesn't know what a loan is. It reads a schema. Same engine, same tests: a denial, an offer, a blocked payment, a limit cut."*

## 2. The contract is general from H0 (lane A)

`schema.json` declares:
- `domain` and `decision_type`: `binary` (deny or block or flag above a threshold), or `ranking` (a per-product score; the top product is offered);
- `outcome_labels` (EN/TA);
- `better_outcome`: how to build the contrastive reference;
- `actionable` fields with grid levels (may be empty, as in fraud);
- `sensitive`, `protected` and `model_input` flags;
- `derived` formulas;
- `contest_route` (bureau correction, lender grievance, bank fraud desk);
- `templates` file.

**No engine module names a domain field.** P20 reviews check this.

**Explanation target, per decision type:**
- **Binary:** the denial log-odds; reference = cases just on the good side of the threshold (v6.1 §4.2).
- **Ranking:** the score **difference** s(A) − s(B) in log-odds, where A is the offered product and B the one the user asks about (default: the next-ranked). Reference = applicants just across the swap boundary, i.e. for whom B narrowly outranked A. Group Shapley and Owen values are computed on this difference, exactly as for credit. (We explain the pairwise gap, not the whole list. NDCG-style ranking SHAP, e.g. RankSHAP, ICLR 2025, answers a different question; say why if asked.)

## 3. D2: product recommendation (H3–H10)

**What it is:** a marketplace screen that shows all products the applicant matches, each with APR, tenor, EMI and charges, ranked by a **disclosed** metric. The Digital Lending Directions 2025 require multi-lender apps to show all matching offers and rank them only by a pre-disclosed metric: a binding rule, cited with its date.

**Data and models (B1):** the same synthetic applicants, plus product terms:
- 4 products: gold loan, personal loan, MSME (Mudra-type) loan, credit card. Each has an APR band and hard eligibility rules (for example, MSME needs an enterprise; a card needs income above X).
- **R1:** a per-product score (one LightGBM, or one model per product) trained on a synthetic "accepted and repaid" label.
- **R3 (planted steering):** R1 + 0.9 to the gold-loan score (the higher APR) if home-based. This is the designed-for steering case.

**"Why not B?" has three layers** (show them in this order):
1. **Ineligible:** a hard rule failed. Show the rule; no attribution.
2. **Unsuitable:** a profile rule ("not suitable for: …"). Show the rule.
3. **Ranked lower:** the s(A) − s(B) gap, with tested reasons (attribution, then the gate). Same badge: "Confirmed driver: tested, this drove the ranking."

**Fixes:** "You'd be offered B if…": the bounded grid, re-scored through the model, with at most 2 actionable fields, jitter-tested. Plus "Apply for B anyway", which records the request and routes it to the lender.

**Steering test (lane A, reusing the proxy test):**
- (a) Flip the occupation to the other-leaning neighbour value. Flag if the top offer changes to a product with a **lower APR** and the gap moved by at least 0.3.
- (b) Cohort view for auditors: the median APR of the top offer by gender, among applicants with matched eligibility.

There is precedent: mortgage steering settlements (Countrywide 2011, $335M; Wells Fargo 2012). Neither involved an algorithmic recommender; say so.

**Story (persona: Selvi Arumugam, a home-based baker; see `docs/PERSONAS-FEATURES.md`):**
- R3 ranks a **gold loan** at a higher APR first, and the MSME loan she asked about third.
- "Why not the business loan?" → eligible; ranked lower because of the Confirmed drivers; steering flag ("changing only your occupation type changes the offer…").
- She taps "Apply for the business loan anyway"; the officer sees the flag.

**Copy (C):**
- About 10 new templates (EN/TA).
- Label the AI: "These offers are ranked by our model on [disclosed metric]".
- Disclose own versus partner products.
- No urgency language ("offer expires!"); consent defaults to "No". This follows RBI's 2026 mis-selling rules: draft 11 Feb 2026; a final version is reported effective 1 Jan 2027. Keep it marked unverified.

## 4. D3: fraud, a blocked payment (H11–H16)

**Data (B1):** our own seeded generator with Sparkov-style readable fields (no Kaggle data in the repo; PCA datasets can't produce readable reasons). About 50k transactions over about 2k users, fraud about 1–2%.
- Five groups: **amount** (vs. the user's usual), **velocity and history** (transactions in the last hour, account age), **device** (new device, SIM change), **payee** (new payee, payee risk), **location and time** (distance from home, hour).
- Injected data errors: city mis-tagged by geolocation; device ID reset after an app reinstall.

**Models (B1):**
- **F1:** gradient-boosted, trained with **class weighting, not SMOTE**; resampling distorts SHAP attributions.
- **F3:** F1 + 0.9 if region R4 (designed-for proxy).

**Engine:**
- **Reference:** genuine transactions just below the alert threshold, from the same user's history if there are at least 20, otherwise the peer group. Never the global mean.
- **Deletion:** donors swap **whole groups**, because velocity features are aggregates.

**Two tiers (required):**
- **Customer:** coarse reasons as ranges, shown **only after "This was me" plus verification** (OTP), so they don't tip off fraudsters.
- **Analyst console:** full reasons, tests and the re-score.
- **Correct-and-re-decide** needs extra authentication, because a "correction" is itself an attack surface.

**Clocks (RBI 2017 customer-liability circular, binding):**
- zero liability if a third-party breach is reported within 3 working days;
- capped liability for reports in 4–7 days;
- a shadow credit within 10 working days.

Show these on the grievance.

**Named misses:** mule rings and network fraud (a query-only explainer can't explain graph structure); adaptive fraudsters.

**Demo (about 15 s; persona: Irfan Qureshi, a vegetable trader):** his 4:30 a.m. mandi payment is blocked after he set up a new phone. He verifies → confirmed driver "new device" → the error check finds the same SIM and number as his registered device → re-scored, it would not have been blocked → the payment is released.

## 5. D4: risk assessment, a credit-line cut on an existing customer (H13–H17)

Rate tiers are dropped.

**Why this case:**
- It reuses the credit data plus 6 months of statement history.
- It's a real early-warning use case: an existing customer is flagged "at-risk", and their card or overdraft limit is cut.
- It has the strongest contest story after the denial, with the same bureau-error path.

**Model:** M1-style, on behaviour features (utilisation trend, bounces, salary-credit gap, new enquiries). **Decision:** binary (flag, then a limit cut).

**Fixes:** "Limit restored if…" via the grid (utilisation, salary credit regular for 3 months).

**Error angle (persona: Aravind Krishnan, who changed jobs):** salary credited under a new employer's name, after a gap month, was treated as "income stopped".

**Alternative if B1 is overloaded:** an insurance-style risk score on the same applicants. Decide at H11; the default is the limit cut.

## 6. Lanes and hour plan

| Lane | Agent | Owns | H0–H10 | H10–H17 |
|---|---|---|---|---|
| **A** | Claude Code | contract, socket, attribution, gate, bias and steering | P2 contract (both decision types) → P5 socket → P6 attribution (binary + difference target) → P7 gate → P10 proxy and steering test | Fraud reference (own history or peers), group-wise deletion; D4 schema; blind freeze |
| **B1** | Codex 1 | `data/`, `fixtures/` | P3 credit generator → P4 M1/M3/M5 + H3 checks → product terms + R1/R3 | Fraud generator + F1/F3 → D4 behaviour data + model |
| **B2** | Codex 2 | `engine/errors/`, `engine/recourse/`, `eval/` | P8 errors → P9 correct-and-re-decide + grid, for binary and "offered B if…" | Fraud "verify" mode; D4 recourse; P17 numbers |
| **C** | Codex 3 | `ui/`, `api/`, `engine/record/`, `copy/` | P11 loan screens → marketplace + "Why not B?" screens → P12 record and consoles → P14 demo cache | Fraud two-tier screens, D4 screen; P13/P15 blind work outside the repo |

(This replaces the lane table in `AGENTS.md` §5 if they ever differ: A now also owns `engine/bias/`; B2 owns `engine/errors/`.)

| Hour | Gate |
|---|---|
| H0–1 | Contract with `binary` and `ranking`; mocks for Meena's loan and Selvi's offer list; repo pushed |
| **H3** | Credit generator and fixtures pass the v6.1 H3 checks (hero, margins ≥ 0.3) |
| H5 | R1/R3 product scores; Selvi is top-ranked for gold loan on R3 and MSME on R1, with a gap of at least 0.3 |
| H6 | Meena's loan end to end (gate mocked) |
| H7 | Gate live for both decision types |
| H8 | "Why not the MSME loan?" end to end; steering flag fires on R3 |
| H9 | Errors by re-score, correct-and-re-decide, grid; DPD rule precision logged |
| **H10** | **D1 + D2 demo path green and cached.** Everyone takes a break, then a review round (P20) |
| H11–16 | D3 fraud |
| H13–17 | D4 limit cut |
| H14–17 | Blind run (credit) on a frozen engine commit |
| H17–19 | Numbers: a credit column as v6.1; recommendation (steering catch on R3, flags on R1); fraud (error catch, F3 catch) |
| H19 | Freeze |
| H19–22 | Slides on the organisers' template; the **3-minute video** |
| H22–24 | Rehearsals and an offline dry run |

**Breaks:** every agent stops its human every 2 hours (`AGENTS.md` §4.3). **Sleep:** between H14 and H20, each person takes one 90-minute sleep, staggered so two people are always awake.

## 7. The 3-minute video

| Time | Content |
|---|---|
| 0:00–0:15 | The problem, and the statement's four functions |
| 0:15–1:30 | Meena's denial: tested reasons → "This looks wrong" → "Would be approved" |
| 1:30–2:15 | Selvi's offer list: "Why a gold loan, not the business loan?" → steering flagged → apply anyway |
| 2:15–2:35 | Same engine: Irfan's blocked payment (after verification) and Aravind's limit cut, 10 s each |
| 2:35–3:00 | What we caught, what we missed; the ask |

## 8. Honest notes for judges

- Deployed recommender explanations today (TikTok, Meta, YouTube) show coarse categories with no contribution and no test. Ours test whether the model really used the reason. Still, say "goes beyond what's required"; never "compliant".
- Fraud vendors give analysts 1–3 reason codes; customers get "security reasons". Our two-tier design reflects this tension rather than ignoring it.
- Recommendation, fraud and limit-cut numbers are **designed-for only**. The blind test is on credit.
- Mark every legal citation's status: binding, draft or report.
