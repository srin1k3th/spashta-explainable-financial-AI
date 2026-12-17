# Spashta: blueprint v6.1 (final, for the event)

K! Hacks 4.0 Finals · FinTech track · 24-hour on-site build, Anna University, Chennai, 17–18 Dec 2026 · v6, 16 Dec 2026 · replaces v5 · **this is the copy we carry on site**

> **Changes from v5**
> 1. **Sensitive fields are never plain reasons.** If confirmed, they go to the fairness section (§4.3).
> 2. **Bank X has "nothing planted"; never "clean".** Its proxy flags are reported and may be true to the model.
> 3. **"Errors that matter" = the re-score delta** with FOIR re-derived; one number per field on screen (§4.6).
> 4. **Proxy blind spots are rewritten around the candidate screen** (§4.6).
> 5. **τ = 10% of Σφ⁺,** the total push toward denial, not of the cut-off distance (§4.3).
> 6. **F9 is built at H8–H10.**
> 7. **The prototype is described exactly** and never ported; its lessons are Q&A ammunition (§7.1).
> 8. **Prototype numbers are design-time sanity checks only** (`prototype/FINDINGS.md`): stale-error rate, persona margins ≥ 0.3 log-odds at H3, gate band, cost range.
> 9. **Tamil-only comprehension stimulus; one badge wording.**
> 10. **Owen values use 20 medoids at both levels,** so they stay exact (≈ 11k rows typical, 15.8k worst). Enquiries are dated. A stage card is appended.

> **v6.1 errata (final judge pass, 16 Dec; details in `rounds/r4-final-verdict.md`)**
> 1. **The late-payment rule needs a tradeline match.** Under our own 30% no-bounce generator, "61+ DPD but no bounce" had 31–33% precision in the prototype. It now fires only when that loan's EMI debits appear in the consented statement (§3, §4.6).
> 2. **Error rules report precision on their firing population,** not a false-alarm rate over all denials. The prototype showed 0/30 and 13/40 for the same rule (§8).
> 3. **The margin rule covers Meena and Farida only.** Arjun is fragile by design (§3).
> 4. **The proxy flip target is the other-leaning value most common among the applicant's 50 nearest neighbours** (§4.6).
> 5. **The prototype pre-hash fixes are done;** hashes are recorded in `BLIND-COMMIT.md`. The cost arithmetic is confirmed (§4.4).
> 6. **No disclosure email.** Per the finalists' group, only coding before the event is prohibited (§7.1).

---

## 1. The problem, scoped

**Restated problem.** When an opaque model denies credit, nobody can say *why*, *which data drove it*, or *whether it was wrong or unfair*. Solve this without replacing or degrading the model. (The statement's functions are examples; we do one decision, a denial, in depth.)

**Clause → design:** "efficiency, accuracy" → query access only · "black boxes" → model-agnostic · "why, data influences" → tested reasons and an influence share · "errors and biases" → re-score ranking, proxy tests with named blind spots · "trust, contest" → greyed reasons, a hash-chained record, correct-and-re-decide.

**Scope:**
- **Users:** applicants first, then officers and auditors.
- **Deployment:** in-perimeter, batched `predict_proba`.
- **Out:** a better model, one-row-per-call endpoints, real bureau/AA/CMS integration, fraud and insurance demos, blockchain, agents.

## 2. The product

**One line:** plug any credit model into Spashta, and every denial comes with reasons tested against that model, the data that drove it, a check for errors and bias, and a way to fix or contest it, in the applicant's language.

**Pitch line:** *We don't ask banks to throw away their models. We make them answerable.*

```
Lender's model (black box) <-- predict_proba on batches --> Spashta engine (inside lender perimeter)
                                                                  |--> Applicant screens (EN | TA | HI)
                                                                  |--> Grievance console (officer) / audit console (auditor)
```

**Five pillars:**
1. **Why:** up to 3 reasons, each a *Confirmed driver* or greyed.
2. **Your data:** what the model saw, with an influence share.
3. **Wrong or unfair?:** fields that look wrong *and* would change the result; sensitive drivers; a proxy test.
4. **Fix or contest:** "would be approved once corrected", tested changes, a one-tap grievance.
5. **Record:** hash-chained.

Applicants see ranges; officers and auditors see exact values.

**Badge (one wording on screens, slides, stimulus and script):** "**Confirmed driver.** Tested: this drove the model's result. It does not mean the record is correct." The native reviewer picks Tamil and Hindi meaning "affected the result", never "verified". They also rule on the prototype's Tamil "(சோதிக்கப்பட்டது)", meaning "tested/checked".

## 3. Data: one labelled-synthetic Indian-lending dataset

**Why synthetic:** legible reasons, one schema, ground truth, no PII. **Limit:** results show the engine behaves as designed, not how real lenders' models behave.

**Schema: 19 model inputs in 5 source groups (the Owen "unions")**

| Group | Features (actionable \*, sensitive †) |
|---|---|
| **Credit history** (bureau) | credit_vintage_months (0–240); max_dpd_12m (0 / 1–30 / 31–60 / 61–90 / 90+); active_loans (0–8); card_utilisation_pct\* (0–100 or no card); enquiries_6m\* (0–12; act by waiting) |
| **Income and work** | occupation† (salaried / shop-based / home-based business / gig / MSME owner); monthly_income (₹8k–₹3L); income_proof\* (salary slip / ITR / bank statement / self-declared); work_tenure_months |
| **Bank statement** (consented, AA-style) | avg_monthly_balance; emi_bounces_6m (0–6); income_regularity (0–1); months_with_lender |
| **Loan ask** | loan_amount\* (₹25k–₹10L); loan_tenure_months\* (6–60); foir_after_loan (derived; formula in the schema) |
| **Profile** | age†; city_tier† (1–3); region_cluster† (R1–R6, synthetic PIN-code clusters) |

- **Gender** is recorded but is never an input; only the bias tests use it.
- **Enquiry dates** are bureau detail, not an input (the model sees the count), so the duplicate rule has dates to check.
- **Tradeline-to-statement match** is also detail, not an input: for each 61+ DPD tradeline, whether its EMI debits appear in the consented statement, and whether each was on time. Generator assumptions (labelled):
  - genuine no-bounce late payers are serviced elsewhere, so there is no match;
  - 70% of stale records match.
  - This makes the rule's synthetic precision high **by construction**, and it's labelled so; the pilot measures the real number.
- **Never generated:** religion, caste, photo, real names.
- **Never an input:** a composite score.

**Generator** (spec pre-event, code on site):
- **Size and splits:** 60,000 rows, fixed seed: 40k train, 10k test, 5k calibration, 5k reference pool.
- **DAG:** region and tier → gender → occupation → income → income proof → age and tenure → credit history (15% thin-file) → bank statement → loan ask → FOIR.
- **Proxy by design:** P(home-based | woman) = 0.30 vs 0.06 for men (labelled assumption).
- **True default:** logit p = b₀ + 1.2z + 1.0·[DPD 61+] + 0.5·[DPD 31–60] + 0.35·bounces + 1.8·(util − 0.5)₊ + 2.0·(FOIR − 0.5)₊ + 0.08·enquiries − 0.4·ln(income/₹30k) − 0.5·regularity + 0.3·[self-declared] + 0.4·[thin × self-declared] + noise, with z ~ N(0,1).
  - Base rate ≈ 8% (assumption).
  - **No term for gender, occupation or region.**
- **The lender denies** if p ≥ t, with about 55% approval (assumption).
- **30% of genuine 61+ DPDs show no bounce** (serviced from another account; assumption). These are the rule's real false alarms.
- **Injected errors** go into the observed record only; models train on them, and the labels are saved:
  - **≈ 0.4% stale 61–90 DPD**, only in records with no genuine late payment;
  - 2% income missing a zero;
  - 1% same-day duplicate enquiries.
- **Why the stale rate is low:** common stale flags teach the model that "late, no bounces" is harmless, and Meena's error stops driving her denial. *Design-time check (FINDINGS):* at 3%, about as common as genuine 61–90 DPDs, the hero vanished; at ≈ 0.4% it held. **H3 threshold:** stale ≤ 1/5 of genuine 61–90 DPDs.

**Fixtures** (B builds M1–M3 and M5 in ≤ 60 min; realistic, not tuned; the engine imports only the adapter):

| Model | What it is | Role |
|---|---|---|
| **M1 "Bank X"** | sklearn MLP → ONNX | Hero black box. **Nothing planted**, which is not the same as clean |
| **M2** | LightGBM | "Same engine, different model" (Q&A) |
| **M3 "Lender Y"** | M1 + 0.9 logit if home-based | Designed-for: the proxy test should fire |
| **M5** | M1 + 0.9 logit if home-based **OR** region R4 | Designed-to-miss: OR redundancy |
| **M4** | Secret wrapper over M1, built by C | Blind test (§8.1) |

**Personas** (`PERSONAS.md`; labelled "synthetic applicant"; values chosen to demonstrate). Meena's and Farida's on-stage outcomes need **≥ 0.3 log-odds of margin from the cut-off**, checked at H3. If one fails, adjust non-hero persona values, never the model. Arjun is exempt: he is fragile by design (prototype: +0.10). What he needs is a shown fix that survives the 5× jitter check.
- **Meena**, 41, Chennai. Home-based tailor wanting ₹1.5L, with a stale 61–90 DPD on a repaid gold loan. She must sit ≥ +0.3 as recorded and ≤ −0.3 once corrected (prototype sanity check under v6's generator: +1.10 / −0.35; FINDINGS).
- **Arjun**, 26, Pune. Gig worker, thin file, self-declared income; fragile and unfamiliar. Recourse: add a bank statement.
- **Farida**, 35, tier-3, salaried. Denied on FOIR, all reasons confirmed, no error. Recourse: a smaller amount or a longer tenure.

## 4. How it works

### 4.1 Socket

- **Interface:** `predict_proba(X) -> p` plus `schema.json` (groups, ranges, monotone directions, actionable fields with grid levels, derived-field formulas, `protected`/`model_input`/`sensitive` flags, threshold).
- **Adapters:** ONNX in-process; HTTP batch (FastAPI, ≤ 5,000 rows per POST).
- **Logging:** every row is counted, cached and logged.

### 4.2 Why: exact Owen values against a contrastive reference

**Reference:** 20 weighted k-medoids from approved applicants just above the cut-off (the closest 10% of approvals, ≈ 275 rows).
- Reasons answer "what separates you from applicants approved near the cut-off?", one method in US Reg B commentary, comment 9(b)(2)-5 (a precedent, not Indian law).
- Selecting on the score correlates features oddly; interventional attribution breaks that, and the on-manifold test uses a different reference.
- The officer view names the reference (the alternative is all applicants).

**Level 1:** the 5 groups are the players. v(S) is the weighted mean of f(x_S, b_−S) in log-odds. 2⁵ × 20 = **640 rows** give exact group Shapley values. A rerun on a second medoid draw (640 rows) reports top-reason agreement.

**Level 2:** exact **Owen values** (Owen 1977) for the features of the top two groups, **on the same 20 medoids**.
- Coalitions with none or all of a group are reused from level 1. That leaves 16 × (2ᵏ − 2) new ones: 480 for credit, 224 for a 4-feature group, 96 for a 3-feature group.
- Features sum exactly to their group's value.
- **Why not 10 rows at level 2 only:** the prototype did that, so its features couldn't sum to their 20-row groups, and the on-screen share mixed two references.
- **Fallback if HTTP is slow:** 10 medoids at *both* levels, about half the rows and still exact. It is noted in the record.

**Influence share (the one number shown per field):** φ_i ÷ Σφ⁺, where Σφ⁺ is the sum of the positive group values (the total push toward denial). It is rounded to 10% and labelled "of what separated you from applicants approved near the cut-off".

**Reason codes:** about 25 (feature × direction × bucket), each with reviewed EN/TA/HI templates.

### 4.3 The Confirmed-driver gate

**Candidates:** the top 3 *non-sensitive* features by Owen value. Sensitive fields are gated separately (below).

| Test | What it does | Independent? |
|---|---|---|
| **Consistency** | Leave-one-out v(N) − v(N∖i) has the claimed sign (free, from the Owen table) | No |
| **On-manifold deletion** | Swap in the i-values of the 20 nearest reference applicants (matched on every *other* feature) whose i-value differs, re-derive derived fields, re-score → Δ_man | **Yes** |
| **Reference class** | The same deletion for every non-candidate feature, enumerated | Comparison set |
| **Bootstrap** | Resample the 20 donor deltas 1,000× for a 90% interval on Δ_man | Covers donor choice |
| **Sufficiency** | Keep the confirmed reasons, set the rest to the reference: still a denial? | — |

**Cost:** each of the 19 features gets exactly one 20-row deletion, as a candidate or as a reference-class member. Add 20 rows for sufficiency, and **the gate is 400 rows**.

**Confirmed driver if** the consistency sign holds **and** the lower bound of Δ_man's 90% interval has the claimed sign and exceeds **max(τ, the 90th percentile of the reference class)**.

**τ = 10% of Σφ⁺** (a lender dial): a confirmed driver must carry at least a 10%-share's worth of realistic effect. Reasons explain the distance from the *reference*. v5's cut-off-based τ gave borderline applicants, the ones who contest, the weakest gate.

**Outcomes:**
- **Fails on-manifold only:** greyed. "The model reacts to this mostly in unusual combinations of data, so we can't confirm it drove your result."
- **Fails both:** not shown.
- **Sufficiency fails:** "This decision depends on many small factors."

**Sensitive fields** (occupation, region, city tier, age; the lender may add more; changes are logged):
- **Never plain reasons.** Their slots go to the next candidates, and shares are not renormalised.
- **Gated the same way.** If confirmed, they appear under "Wrong or unfair?" and are flagged to the officer and auditor. For example: "This model's result leans on your region. Region can stand in for traits we don't collect, such as caste or religion. Flagged for human review." Occupation, age and tier follow the same pattern.
- **If not confirmed,** they appear in the officer view only. They are never in recourse.
- **Why:** the prototype's M1 had zero true risk on occupation and region. Yet it leaned on occupation (Owen ≈ 0.4 log-odds), and before routing, region surfaced as a "driver" (FINDINGS).

**Design-time band (not a result).** The prototype's gate on M1 had no reference class, so ours will be stricter. It showed 43 / 26 / 17 of 86 candidates as shown / greyed / hidden, and 30/30 denials had a confirmed driver (FINDINGS).
- **H9 band:** ≥ 80% of denials with a confirmed driver, and 30–70% of candidates confirmed.
- Outside the band, inspect before turning dials. The slide reports whatever results.

**No random baseline, no permutation null.** For a deterministic model, a permutation *is* the deletion: the statistic, not a null. The bootstrap covers the only randomness, the donor draw, so the reference class is a materiality comparison, not a significance test. The gate targets off-manifold tricks (Slack et al. 2020), which are tested only if S5 is built. Adaptive attacks are untested.

### 4.4 Cost per denial (design arithmetic; measured on site)

| Step | Rows |
|---|---|
| Level 1 + rerun | 1,280 |
| Owen, top 2 groups | ≈ 9,000 typical; 14,080 worst |
| Gate + fragile jitter | 450 |
| **Reasons** | **≈ 10.7k typical; ≤ 15,810 worst** |
| Error re-scores (≤ 4), recourse grid (≈ 360), option jitter (15), proxy flips (≤ 10) | ≤ 390 |
| **Full denial** | **≈ 11k typical; ≤ 16,200 worst** |
| Re-decision after a correction | 51 (full rerun only if still denied) |

The prototype, with 20 medoids at both levels and no coalition reuse, measured **p50 11,041 / p95 16,141 rows** for reasons (FINDINGS), consistent with this arithmetic. Speed: milliseconds in-process, 3–4 POSTs over HTTP; we report p50/p95 rows and seconds per adapter.

### 4.5 Your data

- **What the model saw:** grouped by source (bureau, application, consented statement, derived), with the influence share.
- **Not collected:** religion, caste, name, photo.
- **Not used by this model:** gender.
- **Small print (also in the auditor view):** "Region can stand in for traits we don't collect, such as caste or religion. We can't test that without the trait."

### 4.6 Was it wrong or unfair?

**Error suspects.** Three cross-field rules:
- 61+ DPD on a tradeline whose EMI debits appear in the consented statement, all on time. "No bounce anywhere" isn't enough: under our own generator it had 31–33% precision in the prototype (FINDINGS). With no match, the officer sees "can't be checked against this statement" and the applicant isn't prompted to contest;
- stated income more than 3× away from statement credits;
- two enquiries on the same date.

A kNN anomaly score (a value implausible next to the 40 most similar reference applicants) covers the rest.

**Errors that matter: re-score, not attribution.** For each suspect:
1. Take a plausible value: the rule-implied one (DPD → 0, duplicate removed) or the kNN median.
2. Re-derive FOIR per the schema.
3. Re-score (one row) to get Δ_fix.

**Matters = suspicion × min(1, Δ_fix ÷ Σφ⁺) ≥ 0.15.**
- **Why:** errors often hurt through a derived field. The prototype's "income missing a zero" acted through FOIR: Owen-share ranking caught 0 of 15, re-scoring 10–11 of 12–15 across two runs (FINDINGS; a sanity check).
- **No formula in the schema:** only the field is re-scored, and the record says so.

**One number per field on screen.** The applicant sees the influence share (only if the field is a reason) and, after tapping, the re-decision. Δ_fix only ranks suspects and is never shown as a percentage. The officer sees exact probabilities before and after.

**Honesty:**
- Report each rule's **precision on its firing population**, never a false-alarm rate over all denials. In the prototype, the same rule showed 0/30 on random denials and 13/40 where it fired. The copy still says "looks inconsistent".
- Rule recall is high by construction and labelled so. The blind error type (§8.1) is the honest test.
- The prototype's kNN-only catch on an untargeted type was 2/12, so expect red.

**Confidence flags (S1; never an entitlement):**
- **Fragile:** ≥ 10% of 50 noisy re-scores flip. "Small inaccuracies in your data could change this result."
- **Unfamiliar:** kNN distance above the pool's 95th percentile. "The model has seen few applicants like you."

**Bias.**
- **Direct flip.** M1 and M2 don't take gender as an input, and the screen says so. If a schema marks a protected attribute `model_input: true`, Spashta flips it directly and tells the lender and the auditor.
- **Proxy test:**
  1. **Screen:** per-field gender AUC on the reference pool; fields with AUC ≥ 0.6 are candidates (here, occupation). A logistic model on all inputs reports the joint AUC.
  2. **Flip:** move each candidate to the other-leaning value most common among the applicant's **50 nearest neighbours** (field ignored), then re-score. The global "most common male value" (salaried) is unrealistic for a tailor and masked the planted penalty in the prototype. The neighbour-based target raised M3's catch from 60% to 80–90% (FINDINGS).
  3. **Flag:** only if leaving the woman-leaning value lowers denial log-odds by ≥ 0.3 *and* changes the decision. Without this margin, the prototype's Meena flipped in 40% of noisy re-scores (FINDINGS).
  - **Copy:** "Changing only your occupation type changes the result, and that field is closely linked to gender here. Flagged for human review. A test, not proof of discrimination."
  - The flip is itself off-manifold, and the auditor view says so.
- **Flags on M1, which has nothing planted,** are reported as such, never as false alarms: a network can learn occupation as a stand-in for correlated risk fields.
- **Blind spots: the candidate screen decides, not AND vs OR.**
  1. **Joint proxies:** fields that predict gender only together pass no per-field screen, so none is flipped. Warning sign for auditors: joint AUC well above the best single-field AUC.
  2. **OR redundancy among screened fields:** in M5, a home-based applicant in R4 keeps the region penalty after the flip.
  3. **Diffuse proxies.**
  4. **Traits we don't collect** (caste or religion through region).
  - The cohort audit (S4) sees 1–3 in aggregate. A multi-field screen is future work.

### 4.7 Fix, change, contest

**Correct and re-decide.**
- The applicant taps "This looks wrong". The same model version re-scores the corrected record, with FOIR re-derived: "**Would be approved** once the credit bureau corrects this" or "Would still be declined".
- Bureau fields are corrected via the lender or the credit information company (CIC); self-declared fields need a document.
- The record becomes the correction ticket.

**Changes that would work (a bounded grid, no DiCE).**
- **Grid:** about 360 combinations in one batch, FOIR recomputed. Utilisation current/50/30/10%; enquiries current or wait 6 months; income proof upgrades plausible for the occupation; amount 100/85/70/55/40%; tenure current, +12 or +24 months.
- **Selection:** up to 3 diverse approved options, each changing at most 2 fields, shown as ranges.
- **Robustness:** each is jittered 5×, and one that flips back is marked "fragile".
- **Limits:** sensitive fields are never changed. Search turns greedy above 6 actionable fields.

**One-tap grievance.** A ticket with the record attached and the real clocks:
- the lender's 30 days, then RBI;
- for credit-information errors, ₹100/day after 30 days.

We never suggest the ombudsman reviews commercial judgment.

### 4.8 Record, language, security

- **Record:** JSON with input hash, model version hash, output, reasons with tests, routed sensitive drivers, error re-scores, flags, rows and timestamp. Records are SHA-256 hash-chained. **Replay** re-scores against the recorded version (Q&A).
- **Language:** reviewed EN/TA/HI templates; the engine fills in the numbers. **The MUST path makes no LLM or external call.** On stage, Tamil sits beside English, with at most 2 reasons, because bilingual stacking doubles the length (FINDINGS).
- **Security:** against model extraction, in-perimeter, ≤ 3 options and ≤ 3 re-decisions per decision, rows logged. Against gaming, ranges only and results conditional on proof. Against explainer-fooling, the on-manifold test.

## 5. Trade-offs: each one is a dial with a number

| Dial | Number |
|---|---|
| Accuracy vs simplicity | Confirmed share (EBM gap, S4) |
| Cost: 20 vs 10 medoids | Rows and seconds |
| Reference: near-cut-off vs all applicants | Top-reason changes |
| Strictness: τ and percentile | Confirmed and greyed shares |
| Disclosure: ranges vs exact (S3) | — |

**Judge line:** *"Every transparency trade-off is a dial with a number on it. The bank chooses; Spashta makes the choice visible."*

## 6. Scope

**MUST (green by H14):**

| ID | Feature | Owner |
|---|---|---|
| F1 | Socket: schema loader (incl. `sensitive`, derived formulas), ONNX and HTTP adapters, counted query layer | A |
| F2 | Generator; M1, M3, M5; personas with margins | B |
| F3 | Group Shapley + Owen on the near-cut-off reference; reason codes; influence share | A |
| F4 | Confirmed-driver gate, incl. sensitive routing | A |
| F5 | What the model saw; error detector with re-score ranking | B |
| F6 | Correct-and-re-decide; grid recourse | B |
| F7 | Proxy test; direct flip | B (A if B is late) |
| F8 | EN/TA screens; grievance console; hash-chained record with replay | C |
| F9 | Blind protocol: M4 and secret error split (built H8–H10), scoring (H14–17) | C |

**SHOULD (after H14, in order):** S1 fragile and unfamiliar flags · S2 Hindi · S3 disclosure toggle and downloadable record · S4 cohort audit (Fairlearn) and EBM twin · S5 Slack-style scaffold fixture · S6 LLM polish behind a grounding check, Sarvam voice · S7 cached M2 screen.

**CUT:** fraud, insurance and recommendation models; DiCE; random baselines; permutation nulls; live model upload; conformal sets; twin matching; agents; a multi-field proxy screen.

**If late:** cut S7 first and S1 last. **Never cut:** F4, F5, F6, F9, Tamil.

## 7. Build plan

### 7.1 Pre-event: today, 16 Dec (we travel tonight)

**Rule (finalists' group):** coding before the event is prohibited; everything else is allowed. No disclosure is required. **Allowed before the event:** specs, copy, mockups, generator equations and prompts. **All code** (generator, fixtures, engine, API, UI) is written in the sprint. The one ideation prototype below is a throwaway simulation, not product code; if anyone on the team is unsure it's covered, ask an organiser before H0.

**The ideation prototype (built; frozen today)** is a browser simulation of the full pipeline on synthetic data, in vanilla JavaScript.
- **Files:** `index.html`, `engine.js`, `app.js` (≈ 1,000 lines), plus `FINDINGS.md`.
- **Model:** 36,000 synthetic applicants; a 20-unit MLP trained in the page is the black box.
- **Pipeline,** behind a counted `predict_proba` socket: group Shapley and Owen values, the on-manifold gate, the error detector, recourse, the proxy test, fixtures, and a hash-chained record.

**Before hashing: done.** M5 is built, "single-file" is fixed, and "blind" is relabelled "designed-to-miss" throughout. The prototype now runs v6's settings (30% no-bounce, 20 medoids at both levels). Their SHA-256 hashes are recorded in `BLIND-COMMIT.md`, as evidence that nothing was ported.

**No disclosure email** is required. If a judge asks, answer truthfully with Q&A 8.

**Rules:** it is never ported; it stays in a dated folder outside the repo, and nothing is copied from it. It is used only for design-time sanity checks (cited as such), the comprehension stimulus and Q&A ammunition. It never appears on a slide or as a result.

| Person | Today (hard stops) | Train / later |
|---|---|---|
| A | Prototype fixes + hashes; `METHODS.md`; `CONTRACT.md` (`sensitive`, derived formulas); lane-A prompts | `TESTS.md` |
| B | `GENERATOR_SPEC.md` (≈ 0.4% stale, dated enquiries, 30% no-bounce); `PERSONAS.md` with margins; `EVAL.md`; lane-B prompts | Fixture specs |
| C | EN/TA copy for 3 screens + sensitive-driver copy; native Tamil review (badge first); comprehension check; deck skeleton | `BLIND_SPEC.md` + hash (sent to a third party before H0); Hindi; `REGPACK.md` (NBFC wording); `RUNBOOK.md` |

**Comprehension check:**
- **Who:** 4–6 Tamil-speaking adults who aren't students; about 10 minutes each; verbal consent; no personal data kept.
- **Stimulus:** **Tamil only**, three static screens with the agreed badge: the letter, then the top 2 reasons, then the fix screen. They are static because the prototype loads web fonts.
- **One question:** "What one thing could you fix to get approved?"
- **Reporting:** with fewer than 4 people, drop the row. On stage: "n = X, an informal check, not a study."

### 7.2 On site

Each person runs at most 2 Claude Code sessions, in separate worktrees, against mocks.

| Hour | Gate |
|---|---|
| H0–1 | Read the official statement. Repo, `CONTRACT.md` types, mocks served |
| **H3** | **Generator:** base rate 8% ± 1; approval ≈ 55%; ≈ 30% of genuine 61+ DPDs with no bounce; stale ≤ 1/5 of genuine 61–90 DPDs. M1, M3, M5 built. **Hero:** Meena's stale DPD is M1's top driver, and correcting it flips her. **Margins:** every persona outcome ≥ 0.3 log-odds. Fixes: lower the stale rate and retrain (≤ 30 min), or adjust non-hero persona values |
| H6 | Meena end to end: Owen → reason codes → EN/TA screen (gate mocked) |
| **H8–10** | **C builds M4 and the secret error split** on C's laptop (≈ 5 lines plus an injection script), while C's screens are still on mocks |
| H9 | Gate live with sensitive routing; H9 band; Meena's DPD flagged by re-score with a tradeline match; DPD-rule precision on its firing population logged; "would be approved" works |
| H12 | Proxy test fires on M3; grid validated; grievance lands with its record |
| **H14** | **Demo path green; everything cached** |
| H14–17 | SHOULDs; blind run on a frozen engine commit |
| H17–19 | Numbers on the test split |
| H19 | Freeze |
| H19–22 | Slide, screenshots, backup video |
| H22–24 | Three rehearsals; offline dry run |

**If H9 slips past H11:** drop the SHOULDs and the rerun. Keep the blind run, cut to 100 denials.

## 8. Evaluation: the numbers slide

The header reads: "Synthetic data and fixture models. Designed-for numbers are high by construction; the blind column is the honest one. Misses in red." Prototype numbers never appear on this slide.

| Dimension | Designed-for | Designed-to-miss / blind |
|---|---|---|
| Errors | Per injected type: recall, and **precision on the rule's firing population** (genuine no-bounce late payers included), ranked by re-score | **Blind:** secret error type, caught / missed |
| Bias | M3 catch rate; **flags on M1, nothing planted** (may be true to the model) | **M5:** caught vs missed, mechanism named. **M4:** flagged or not |
| Gate | % confirmed / greyed / hidden; sensitive drivers routed | M4 greyed rate; scaffold (S5) |
| Fix, recourse, flags, cost | % approvable once corrected; % with an option; flag rates; rows, p50/p95 s; M1 accuracy unchanged | — |
| Comprehension | Letter vs Spashta, Tamil only, n = 4–6, informal | — |

### 8.1 Blind protocol

1. **Today:** C writes `BLIND_SPEC.md`: one model defect of any kind and one error type, both expressible in the schema. Before H0, its SHA-256 goes in a timestamped message to a third party (an organiser, a mentor or the finalists' group), so the reveal can be checked.
2. **H8–H10:** on C's laptop, outside the shared repo, C builds M4 (a wrapper over M1, served on localhost by the HTTP adapter) and a test-split copy with the secret error injected. The labels stay on that laptop.
3. **H14–17:** A and B freeze the engine at a recorded commit. C scores catches and misses on 200 denials, then reveals the spec so the hash can be checked.
4. **Rules:** no engine change before scoring. Later fixes are reported pre-fix and post-fix, separately.
5. **Honest limit:** the run is blind to the builders, not to the method; C has read `METHODS.md`.

## 9. Demo: five scenes, five minutes

| Time | Scene |
|---|---|
| 0:00–0:30 | **1. The letter.** Meena (synthetic applicant): "Not eligible". Slide: "13.34 lakh complaints reached RBI's ombudsman system in FY25; loans and advances were the largest category (29.25%)" (RBI Ombudsman Annual Report 2024-25). |
| 0:30–1:25 | **2. Reasons you can test.** EN and TA side by side, 2 reasons. Top: "A repayment more than 60 days late appears in your credit history", with the **Confirmed driver** badge. One reason is greyed, its tested effect shown. |
| 1:25–2:45 | **3. Hero: contest what matters.** "Your credit record shows a 61–90-day late payment, but the EMIs for that loan in your bank statement were all paid on time." One number: **[X]%** of what separated her from near-cut-off approvals. She taps "This looks wrong". Same model, same version: "**Would be approved** once the credit bureau corrects this." The diff and the clocks are shown. |
| 2:45–3:35 | **4. The auditor's view.** On M3, changing only "home-based" to "shop-based" flips [X]% of [N] home-based denials; occupation predicts gender (AUC [Y]). Then Bank X: nothing planted, [k] flags. If k > 0: "A neural net can learn to lean on occupation by itself." Region caveat. |
| 3:35–4:15 | **5. The lender's desk.** Meena's grievance arrives with the record (tests, inconsistency, re-score, hash). The officer sees exact values. |
| 4:15–5:00 | **Close (45 s).** A blind catch, a blind miss, and the M5 miss with its mechanism. Ask: a lender or auditor for a shadow pilot on past denials. |

The spoken lines are on the Stage card.

**Stage rules:**
- Everything is cached, with a one-keypress fallback and a backup video.
- Tamil always appears beside English.
- No sensitive field appears in scene 2.
- [X], [N], [Y] and [k] are measured on site, never taken from this document or the prototype.

## 10. Business case

**Buyer:**
- **Primary:** at a digital lender (bank or NBFC), the **head of grievance redressal or principal nodal officer** (customer-service budget) and **model risk** (compliance budget). Not the data scientists, who already have SHAP.
- **Second:** **auditors and validators**, through query access alone.

**Why a lender pays: explanations decide which data errors are worth fixing.** Validation says a field is *inconsistent*; Spashta re-scores to show whether correcting it *changes this denial*.
1. **Wrong denials are lost revenue:** the dominant term below, and the first pilot metric.
2. **Data errors have a price:** ₹100/day after 30 days on credit-information complaints; RBI escalation after 30 days.
3. **Reasons are already mandatory** for banks (Fair Practices Code; NBFC wording unverified).
4. **Audit evidence:** a per-decision record, in line with FREE-AI (a committee report, not a regulation).

We don't make lenders more contestable in law. We make the contests they already get cheaper, faster, and more often closed at the first desk.

**Wedge and friction:**
- **Wedge:** small-ticket digital lending under the Digital Lending Directions (automated decisions, high grievance volume; assumption).
- **Friction:** an in-perimeter install, a schema, a batch endpoint and a ~5k-row sample make for a long enterprise sale.
- **Plan (unvalidated):** lenders that already have a batch API, a guided schema form, and an **auditor engagement first** (query access only).

**Competitors:**
- FICO and the bureaus explain their own scores.
- Zest AI (US) sells underwriting models (per its public materials).
- Fiddler, Arthur, TruEra, Clarify and Vertex XAI serve data scientists.
- **AryaXAI** (Arya.ai, acquired by Aurionpro in 2024) is the **closest competitor, and better resourced**.
- Our wedge is the applicant-facing tested loop in Indian languages.

**Products (pricing is a hypothesis):** a per-decision API, per-grievance handling, an annual audit licence.

**Bottom-up (every assumption labelled).** Context (sourced): 13.34 lakh ombudsman complaints in FY25, 29.25% about loans (≈ 3.9 lakh, our arithmetic). Lenders' own volumes aren't public in aggregate (unverified).

| # | One mid-size digital lender | Value | Status |
|---|---|---|---|
| A1–A2 | Decisions per month; denial rate | 1,00,000; 50% → 50,000 | Assumptions |
| A6 | Denials driven by a correctable data error | 1% → 500 | Assumption; first pilot metric (our injection rate is not evidence) |
| A7 | Of those, approved once corrected | 50% → 250 | Assumption |
| A8 | Net contribution per recovered loan | ₹3,000 → **₹7.5 lakh/month** | Assumption |
| A3–A5 | Grievances (2% → 1,000) × ₹400 cost × 30% handling-time cut | **₹1.2 lakh/month** | Assumptions |
| | **Value to the lender** | **≈ ₹8.7 lakh/month** | Derived |
| P1–P2 | ₹2 per explained denial + ₹50 per grievance | **₹1.5 lakh/month ≈ ₹18 lakh/year** | Hypothesis |

**Sensitivity:**
- A6 × A7 × A8 is about 86% of the value. At A6 = 0.1%, value falls to about ₹1.95 lakh/month, barely above the price. So the pilot measures A6 first.
- 50 such lenders (assumption) ≈ ₹9 crore/year: a sizing template, not a market claim.

**Regulatory hooks (`REGPACK.md`):**

| Hook | Status and content | Use |
|---|---|---|
| RBI Fair Practices Code | Banks: main rejection reasons in writing (2007 circular). NBFC wording unverified | Tested reasons |
| RBI (Digital Lending) Directions, 2025 | Issued 8 May 2025; escalate to RBI CMS after 30 days | Grievance clock |
| Credit-information compensation (RBI/2023-24/72) | ₹100/day after 30 days | Correction clock |
| RB-IOS 2026 | From 1 Jul 2026; "commercial judgment" non-maintainable | No overturn promised |
| DPDP Act s.11 and Rules 2025 | s.11 from about May 2027 (unverified); not a right to explanation | "What the model saw" |
| RBI FREE-AI report | 13 Aug 2025; committee report | Framing only |
| US Reg B, comment 9(b)(2)-5 | US precedent, **not Indian law**: compare with applicants "at or slightly above the minimum passing score" | Our reference |
| RBI model-risk "para 49" | (unverified) | Not on stage |

## 11. Q&A

The **top 8 answers** are on the Stage card (appendix). Further answers:

| Question | Answer |
|---|---|
| Why compare with near-cut-off approvals? | It's the applicant's question: "what separates me from people who got approved?" US Reg B commentary names it as an accepted method; we borrow the convention, not the law. |
| Why didn't region or occupation show up as a reason? | Sensitive fields never appear as plain reasons. If the model leans on them, they appear in the fairness section, flagged for review. |
| Deployment? Cost? | An in-perimeter enterprise sale. We start with auditors (query access only) and with lenders that already have a batch API. About 11k rows per denial typical, ≤ 16k worst, measured on site. |
| Can the ombudsman overturn Meena's loan? | No, and we never say so. Her routes are the grievance desk and data correction. |
| Doesn't the late-payment rule flag genuine late payers? | It did, two to one, in our own simulation, when it only checked "no bounce". So it now fires only when that loan's EMIs appear in the statement. Our synthetic precision is by construction; a pilot measures the real one. |
| Can a model built to fool explainers pass? | The known trick (Slack et al. 2020) relies on off-manifold queries, which the on-manifold test targets. [If S5 is built: our result.] Adaptive attacks are untested. Replay is available. |

## 12. Red lines

- No claimed integration (bureau, AA, CMS), pilot, partner or customer. Every persona is labelled "synthetic applicant".
- Never say a model "is fair" or "clean", that a test "proves" bias, or that a confirmed driver is a true fact.
- No sensitive field shown as a plain reason.
- No legal entitlement claimed (review, explanation, overturn). Cite only the regulatory hooks, with their statuses.
- Synthetic numbers are never evidence about real lenders. Designed-for numbers are never called blind. Prototype numbers are never results and never go on a slide.
- Keep these marked unverified: the s.11 date, NBFC wording, "para 49", competitor details and every business assumption.
- No code before H0. The prototype is never ported, and nothing is copied from it.
- The opening stat appears with its source. [X], [N], [Y] and [k] come only from on-site measurement.

## 13. Honest self-score

| Axis | v3.1 self | Judge r1 | v4 self | Judge r2 | v5 self | Judge r3 | **v6 self, if H14 is green** | Why |
|---|---|---|---|---|---|---|---|---|
| Innovation | 8.5 | 6.5 | 7.0 | 6.5 | 7.0 | 7.0 | **7.0** | Same methods; sharper blind-spot story |
| Implementation | 8.5 | 5.5 | 7.0 | 6.5 | 7.0 | 6.5 | **7.0** | F9 off H12; methods de-risked by simulation |
| Impact | 8.0 | 7.0 | 7.5 | 7.5 | 7.5 | 7.5 | **7.5** | |
| Business value | 7.0 | 4.0 | 6.0 | 6.0 | 6.5 | 6.5 | **6.5** | A6 still a guess, labelled |
| Feasibility | 8.5 | 5.0 | 7.5 | 7.0 | 7.0 | 7.0 | **7.0** | Lane B still heaviest |
| Presentation | 8.5 | 7.0 | 8.0 | 7.0 | 7.5 | 7.0 | **7.5** | Scene 4 safe either way; one number; no sensitive reason |
| **Overall** | **8.2** | **6.1** | **7.2** | **6.8** | **7.1** | **7.0** | **≈ 7.1** | |

- **Calibration:** our self-scores ran 2.1, 0.4, then 0.1 points above the judge's. Expect **7.0–7.3**.
- **Judge r4 (final):** 7.1 for v6 as written; **7.3 with the v6.1 errata** (business value 6.0 → 6.5 once the hero rule's precision is fixed).
- **P(H14 green):** about 55% (our guess). If it slips to H17, expect about 6.5.
- **Biggest risk:** lane B. The H3 checks are the early warning. If F6 isn't working by H11, A takes F7.
- **Biggest driver:** scenes 2→3, then the slide showing what we missed.

---

## Appendix: Stage card (print this page)

**Scenes (5:00)**

| # | Time | Key line |
|---|---|---|
| 1 | 0:00–0:30 | "13.34 lakh complaints reached RBI's ombudsman in FY25. Lenders must give reasons. Usable reasons don't exist." |
| 2 | 0:30–1:25 | "Spashta got a schema and an endpoint. Nothing else." → "**Confirmed driver.** Tested: this drove the model's result. It does not mean the record is correct." → "So this late payment really did decide it. Is it real?" |
| 3 | 1:25–2:45 | "About [X]% of what separated you from applicants approved near the cut-off. A confirmed driver on data that looks wrong: that's what to contest." → "**Would be approved** once the bureau corrects this." |
| 4 | 2:45–3:35 | "Same engine, a different lender's model, query access only." → "Flagged for human review. A test, not proof." → "Bank X: nothing planted; [k] flags. That's why you test, not trust." |
| 5 | 3:35–4:15 | "The grievance arrives with its evidence: tests, inconsistency, re-score, hash." |
| Close | 4:15–5:00 | "What we caught, and what we missed." → "**Explanations decide which data errors are worth fixing.**" → Ask: a shadow pilot on past denials. |

**Top 8 Q&A (one line each)**
1. *"Confirmed" means true?* No: the model used it. A confirmed driver on data that looks wrong is what to contest.
2. *Isn't it just Shapley again?* The on-manifold test is independent: realistic points, a different reference. A permutation is the statistic, not a null; we bootstrap the donors.
3. *Isn't synthetic data circular?* The designed-for column is, and it's labelled. The blind column isn't: its spec's hash went to a third party before H0.
4. *Is Meena rigged?* Her values are chosen. The model isn't: a 3% stale rate in simulation taught it to ignore the error, so we cut the rate and check at H3, with margins.
5. *Does the bias test miss things?* Yes: the per-field screen misses joint proxies, OR redundancy (M5), diffuse proxies and uncollected traits. The cohort audit sees them in aggregate.
6. *Isn't it just data validation?* Validation says a field is inconsistent; we re-score to show whether correcting it changes *this* denial.
7. *Why no LLM or agent?* An LLM explaining a black box is a second black box. An agent needs a trustworthy signal, and this gate is that signal.
8. *Was anything built before?* Specs, copy, and a throwaway browser simulation to sanity-check the method. Nothing ported; everything you see was coded here.
9. *Doesn't the DPD rule flag genuine late payers?* It did, two to one, in simulation, when it only checked "no bounce". Now it fires only when that loan's EMIs appear in the statement.

**H-gates:**
- H3: generator, hero, margins ≥ 0.3.
- H6: Meena end to end.
- H8–10: C builds M4 and the secret split.
- H9: gate live, sensitive routing, band.
- H12: proxy test on M3, grid, grievance.
- **H14: demo green, cached.**
- H14–17: blind run on a frozen commit.
- H19: freeze.
- H22–24: three rehearsals.

**Red lines:**
- No claimed integration, pilot or customer.
- Never "fair", "clean", "proves", or "confirmed = true".
- No sensitive field as a plain reason.
- No legal entitlement.
- Designed-for is never called blind; prototype numbers are never results.
- Unverified stays marked.
- [X], [N], [Y], [k] are measured on site only.
