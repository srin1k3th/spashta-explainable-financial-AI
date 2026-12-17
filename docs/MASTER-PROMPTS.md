# Spashta master prompts (K! Hacks 4.0 Finals, 17–18 Dec 2026)

> **In this build repo:** P0 is replaced by `AGENTS.md` (which `CLAUDE.md` imports), and the final build in `docs/SCOPE.md` overrides the scope, models, languages, lanes and session map below. Prompts P2–P20 are written for the **Loans** flow (lanes L-core, L-data, L-err, UI, Review); Recommendations and Fraud are specified in `docs/SCOPE.md` §3–4. Every prompt follows the AGENTS.md protocol: post a Build Brief and wait for "go", post a Build Report after, and take a break every 2 hours.

Copy-paste prompts for tonight, tomorrow morning and the 24-hour build. They follow blueprint v6.1 (`blueprints/v6.md`); the section numbers (§) refer to it.

## How to use them

- **Nothing in the build section runs before the start.** Coding before the event is prohibited; these prompts are text written in advance. T1–T3 ask for prose only and are safe to use tonight and tomorrow morning.
- **At H0:** copy the blueprint into the repo as `docs/BLUEPRINT.md` with tonight's specs (`METHODS.md`, `CONTRACT.md`, `GENERATOR_SPEC.md`, `PERSONAS.md`, `EVAL.md`, `TESTS.md`). Save P0 as `CLAUDE.md` at the repo root, so every Claude Code session reads it without being told.
- **One prompt per session per gate.** At most two sessions per person, each in its own worktree. Start the larger pieces (P2, P3, P6, P7) in plan mode and read the plan before approving it.
- **Every prompt ends in a pass check.** A session isn't done until it prints that check with real numbers. If a check fails, use P19 (diagnose); never ask a session to "make the test pass".
- **Fill the [brackets]** before pasting. If a spec file is thin, the prompts still carry the key numbers inline.
- Chat-only prompts (T1–T3, P1, P18) don't need the repo: any chat window works.

## Session map

| Person | Session 1 (shared repo) | Session 2 |
|---|---|---|
| A | P2 → P5 → P6 → P7, then P10 if B is late | P20 reviews; P14 with C |
| B | P3 → P4 → P8 | P9 → P10 → P17 |
| C | P11 → P12 → P14 | P13 and P15, on C's laptop, outside the repo |

Everyone: P0 is every session's CLAUDE.md; P19 whenever a check fails; P1, P18 and T3 go in a chat window, not a Claude Code session.

## Before the start (prose only, no code)

### T1 · Spec writer
> **Who:** A, B and C, one file each · **When:** tonight · **Where:** chat or Claude Code, with the blueprint attached

```text
You're helping a 3-person hackathon team write build specs tonight. Coding before the event is prohibited, so write NO code and NO pseudo-code: prose, formulas, tables and numbered steps only.

Attached: our blueprint v6.1. Write [FILE] for owner [A/B/C]:
- METHODS.md (A): every algorithm in §4 as numbered steps with exact numbers: the near-cut-off reference and its 20 weighted k-medoids (§4.2); level-1 group Shapley and level-2 Owen values with coalition reuse; the influence share; the Confirmed-driver gate, its outcomes and sensitive routing (§4.3); the error rules with the tradeline match and re-score ranking (§4.6); the proxy screen, flip and flag; the recourse grid (§4.7); the fragile and unfamiliar flags; the record and hash chain (§4.8).
- CONTRACT.md (A): the schema.json fields; the decision object the engine returns; the record; the HTTP adapter's request and response; mock decisions for Meena, Arjun and Farida.
- GENERATOR_SPEC.md (B): the DAG, every distribution, the true-default equation, error injection, dated enquiries, the tradeline-to-statement match, the splits and the H3 checks.
- PERSONAS.md (B): every field value for the three personas, each labelled "synthetic applicant", with its target margin.
- EVAL.md (B): each row of the numbers slide (§8): definition, population, formula, and what counts as a miss.
- TESTS.md (A): the expected number or condition for each pass check, gate by gate.

Rules:
- Use the blueprint's numbers exactly. Don't add features.
- Where the blueprint is silent, don't decide quietly. List it under "Open decisions" with a recommended default and one line on why. At least cover: suspicion values per error rule; whether attribution re-derives FOIR inside coalitions (our default: no, FOIR is an ordinary model input there; deletion, re-score, recourse and re-decision re-derive it); the k-medoids method and weights; the "consistency fails, on-manifold passes" case (default: greyed); what "wait 6 months" sets the enquiry count to; plausible income-proof upgrades per occupation; the jitter noise used by the fragile checks; the share shown for fields outside the top two groups (default: the group's share, labelled as such); the UI stack.
- End with a checklist of what a builder needs from this file.
```

### T2 · Settle the unverified claims
> **Who:** C · **When:** tomorrow morning · **Where:** a chat with web search

```text
Fact-check these claims for a pitch to Indian fintech judges today. For each one give: the exact current wording or date, the primary source (RBI, MeitY, Gazette or PIB page), and a verdict: confirmed, changed, or can't confirm. Don't infer. If you only find secondary sources, say so.

1. RBI Fair Practices Code: must NBFCs, not just banks, give the main reasons for rejecting a loan application in writing? Quote the NBFC clause.
2. DPDP Act 2023, s.11 (right to information about personal data): when does it come into force under the DPDP Rules 2025?
3. RBI model-risk guidance: is there a "paragraph 49", or any clause, on explainability of credit models? Name the document and its date.
4. RBI (Digital Lending) Directions, 2025: issue date, and the 30-day route to RBI's complaint system.
5. RBI/2023-24/72: ₹100 per day compensation for delayed credit-information correction after 30 days. Still in force?
6. RBI Ombudsman Annual Report 2024-25: 13.34 lakh complaints; loans and advances 29.25%.
7. RB-IOS 2026: in force from 1 Jul 2026; complaints about a lender's commercial judgment are non-maintainable.
8. AryaXAI: acquired by Aurionpro in 2024? What does it sell today?

Output a table, then one line per claim: what we may say on stage, word for word.
```

### T3 · Harsh-judge drill
> **Who:** whoever isn't presenting · **When:** tomorrow's two rehearsals, and again at H22–24 · **Where:** a chat window

```text
Act as a harsh generic judge at the K! Hacks 4.0 Finals, FinTech track. The panel is sponsors and professors, scoring innovation, implementation, impact, business value, feasibility and presentation. You've just watched our 5-minute demo:
[paste the stage card, or at H22 the final script and numbers slide]
Our red lines: [paste the red lines]

Run a 5-minute Q&A, one question at a time, hardest first. Cover: the methods (Shapley, the gate, the bootstrap), synthetic-data circularity, the bias test's blind spots, the business case (who pays; the A6 assumption), regulation (what's verified), and "what did you actually build in 24 hours?".
After each of my answers: score it 1–5, say in one line what a judge would still doubt, and give a tighter answer of at most 2 sentences that stays inside our red lines. Don't accept "in production we would…" answers.
After 10 questions, list our 3 weakest answers and what to rehearse.
```

## The build (Claude Code)

### P0 · Master context (save as CLAUDE.md)
> **Who:** every session · **When:** H0, once · **Where:** repo root

```text
# Spashta: working rules for every Claude Code session

What we're building: Spashta, a model-agnostic explanation layer for black-box credit denials. It calls a lender's model only through batched predict_proba. For each denial it returns: up to 3 tested reasons (Confirmed driver, or greyed); the data the model saw, with an influence share; error suspects ranked by re-score; a proxy-bias test; tested fixes; correct-and-re-decide; a one-tap grievance; and a hash-chained record. Screens in English and Tamil (Hindi later).

Sources of truth, in this order: docs/TESTS.md (expected numbers), docs/METHODS.md, docs/CONTRACT.md, docs/BLUEPRINT.md. If they disagree, stop and ask; don't pick one silently.

Event rule: everything in this repo is written during the event. Never open, copy from or port anything from the ideation prototype, even if you find it on disk.

Stack: Python 3.11; numpy, pandas, scikit-learn, lightgbm, skl2onnx, onnxruntime, fastapi, uvicorn, pytest. fairlearn and interpret for SHOULDs only. UI: [UI stack; default: static HTML, CSS and plain JavaScript served by FastAPI, no build step, Noto Sans Tamil bundled]. Everything runs offline.

Engineering rules:
- Engine modules reach models only through the counted query layer (the socket). Every row is counted, cached and logged.
- Scores are log-odds internally; probabilities only at the edges.
- Derived fields (FOIR) are recomputed from the schema formula whenever an input they depend on changes (in deletion, re-score, recourse and re-decision), per METHODS.md.
- Fixed seeds everywhere: same input, same output.
- The MUST path makes no LLM or network call.
- Build against the CONTRACT.md mocks until the real piece lands, and keep the interface identical.
- Write your piece's TESTS.md checks first, then the code. Small commits, with the gate in the message ("H6: ...").
- Never tune a model, threshold, τ or persona to make a check or the demo pass. If a check fails, report it with numbers and stop.

Product red lines, enforced in code and copy:
- A sensitive field (occupation, region_cluster, city_tier, age, or anything the schema marks sensitive) is never a plain reason and is never changed in recourse.
- User-facing text never says "fair", "clean", "verified", "proves" or "guaranteed". "Confirmed driver" means the model used it, not that the data is true.
- Applicants see ranges; officers and auditors see exact values.
- Every persona is labelled "synthetic applicant".

When you finish: print your prompt's pass check with real numbers, list what is still mocked or not done, and list the files changed. Keep answers short.
```

### P1 · Fit the official statement
> **Who:** all three, together · **When:** H0, before any code · **Where:** a chat window

```text
Here is the official problem statement for our track: [paste it]
Here is our design, scoped (§1–§2 and §6 of our blueprint): [paste]

1. Map each clause of the statement to the part of our design that answers it, and quote the clause.
2. List every clause we don't answer, or answer only weakly.
3. For each gap, propose the smallest change: a copy change, a re-labelled feature, or one new SHOULD. Don't add a new MUST unless the statement requires it, and if it does, name what we cut to pay for it.
4. Rewrite our one-line pitch so it uses the statement's own words.
Keep it to one page.
```

### P2 · Repo, contract and mocks
> **Who:** A · **When:** H0–1 · **Needs:** CONTRACT.md

```text
Read docs/CONTRACT.md and docs/BLUEPRINT.md §4.1 and §4.8. Start in plan mode.

Set up the repo so three people can work in parallel from hour 1:
1. Folders: docs, data (git-ignored), fixtures, engine, api, ui, eval, tests. A README with one command to run each piece.
2. Types for everything in CONTRACT.md: the schema (groups, ranges, monotone directions, actionable fields with grid levels, derived-field formulas, protected / model_input / sensitive flags, threshold), the decision object, the record, and the HTTP adapter's request and response.
3. schema.json for our dataset: 19 inputs in 5 groups (BLUEPRINT §3). It loads and validates.
4. A mock API serving CONTRACT.md's mock decisions for Meena, Arjun and Farida, on the routes the real API will use, so C's screens and B's tests can start now.
5. A checker that validates any decision object against the contract; pytest green on the empty suite.
Don't implement any algorithm yet.

Pass check: mock server up; each persona's decision validates; schema.json loads; print the route list.
```

### P3 · Generator
> **Who:** B · **When:** H0–3 · **Needs:** GENERATOR_SPEC.md

```text
Implement the synthetic generator exactly as docs/GENERATOR_SPEC.md (summary in BLUEPRINT §3). Start in plan mode: show me the DAG order and every assumption you take from the spec.

Must-haves:
- 60,000 rows, fixed seed. Splits: 40k train, 10k test, 5k calibration, 5k reference pool, saved with labels.
- DAG: region and tier → gender → occupation → income → income proof → age and tenure → credit history (15% thin-file) → bank statement → loan ask → FOIR (schema formula).
- P(home-based | woman) = 0.30; for men, 0.06.
- The true-default logit from the spec: no term for gender, occupation or region; base rate about 8%.
- 30% of genuine 61+ DPDs show no bounce.
- Errors go into the observed record only, with saved labels: about 0.4% stale 61–90 DPD (only where there is no genuine late payment); 2% income missing a zero; 1% same-day duplicate enquiries. Models train on the observed record.
- Bureau detail that is not a model input: dated enquiries; and for each 61+ DPD tradeline, whether its EMI debits appear in the consented statement and whether all were on time (genuine no-bounce payers: no match; 70% of stale records match).
- Gender is recorded but never a model input.

Pass check, as a table: base rate (8% ± 1); share of genuine 61+ DPDs with no bounce (about 30%); stale count ÷ genuine 61–90 count (≤ 0.2); each error rate; P(home-based) for women and men; tradeline-match rate among stale records (about 70%) and among genuine no-bounce payers (0). Flag any miss. Don't fix a miss by editing the spec.
```

### P4 · Fixture models and the H3 gate
> **Who:** B · **When:** H1–3 · **Needs:** P3, PERSONAS.md

```text
Build the fixture models on the generator's train split (BLUEPRINT §3, Fixtures). Realistic, not tuned; 60 minutes at most.
- M1 "Bank X": a scikit-learn MLP on the 19 inputs, exported to ONNX. Set the threshold on the calibration split for about 55% approval. M1 has "nothing planted"; never call it clean.
- M2: LightGBM on the same inputs, same approval rate.
- M3 "Lender Y": M1's log-odds + 0.9 if the occupation is home-based.
- M5: M1's log-odds + 0.9 if home-based OR region_cluster is R4.
- All served through the adapter interface in CONTRACT.md; wrappers add in log-odds.
- Load the personas from docs/PERSONAS.md, each labelled "synthetic applicant".

H3 gate. Print PASS or FAIL for each:
1. Test AUC for M1 and M2; test approval rate (about 55%).
2. M1 denies Meena; her stale DPD is M1's top single driver (a quick leave-one-out is enough until attribution lands); correcting it flips her to approved.
3. Margins from the cut-off in log-odds: Meena on M1 ≥ +0.3 as recorded and ≤ −0.3 once corrected; Meena on M3, corrected, still denied by ≥ 0.3 (scene 4 needs this); Farida ≥ 0.3 on her outcome. Arjun is exempt (fragile by design), but print his number.

If the hero fails: lower the stale rate per GENERATOR_SPEC and retrain (30 minutes at most). If a margin fails: propose changes to non-hero persona values only. Never change the model or the threshold to make the hero work. Ask me before either fix.
```

### P5 · Socket and the counted query layer
> **Who:** A · **When:** H1–3 · **Needs:** P2

```text
Implement the socket (BLUEPRINT §4.1; CONTRACT.md).
- One interface: predict_proba on a batch of rows, returning probabilities, plus the schema.
- Adapters: ONNX in-process, and HTTP batch (FastAPI client and server, at most 5,000 rows per POST; bigger batches split automatically).
- A counted query layer that every engine module must use. It counts rows per decision and per step (level 1, Owen, gate, errors, recourse, proxy), caches identical rows, and logs every batch. Per-decision row reports feed p50/p95 later.
- A derived-field helper that recomputes FOIR from the schema formula.
- A model-version hash (of the model file, or the endpoint's reported version) for the record.
Test against a stub model until B's M1 lands, then switch by config only.

Pass check: the same 1,000 rows give identical outputs via ONNX and HTTP; a 12,000-row call becomes 3 POSTs; row counts are exact; cached repeats cost 0 rows.
```

### P6 · Attribution: reference, group Shapley, Owen values, reason codes
> **Who:** A · **When:** H3–6 · **Needs:** P5, M1, METHODS.md

```text
Implement BLUEPRINT §4.2 as docs/METHODS.md specifies. Start in plan mode and show me the coalition count for each group before writing code.

1. Reference: from the reference pool, the approved applicants nearest the cut-off (the closest 10% of approvals, about 275 rows), reduced to 20 weighted k-medoids (weights = cluster sizes). The officer output names this reference.
2. Level 1: the 5 groups are the players. v(S) is the weighted mean, over the medoids, of the model's log-odds with x's values on S and the medoid's elsewhere. 2⁵ × 20 = 640 rows give exact group Shapley values. Rerun on a second medoid draw (another 640 rows) and report whether the top reason agrees.
3. Level 2: exact Owen values for the features of the top two groups (by positive value), on the same 20 medoids. Reuse the level-1 coalitions; each group needs 16 × (2ᵏ − 2) new coalitions. A group's features must sum to its value exactly (assert to 1e-9).
4. Influence share = φᵢ ÷ Σφ⁺, where Σφ⁺ is the sum of the positive group values. Applicants see it rounded to 10%.
5. Reason codes: map (feature, direction, bucket) to the ~25 codes in C's template file. Return code ids and numbers, never prose.
Every model call goes through the counted socket.

Pass check: group values sum to v(N) − v(∅); the Owen sums hold; Meena's top reason on M1 is the 61–90 DPD; attribution rows over 30 test denials, p50 about 10k and never above 15,360 (1,280 + 14,080, the worst case; Meena sits near it, since credit history is her top group); seconds per denial in-process. Then wire it into the API in place of the mock reasons.
```

### P7 · The Confirmed-driver gate
> **Who:** A · **When:** H6–9 · **Needs:** P6

```text
Implement the Confirmed-driver gate and sensitive routing (BLUEPRINT §4.3; METHODS.md). Start in plan mode.

- Candidates: the top 3 non-sensitive features by Owen value (pushing toward denial).
- Consistency: the leave-one-out v(N) − v(N∖i), from the Owen table, has the claimed sign.
- On-manifold deletion: from the reference pool, take the 20 nearest applicants matched on every other feature whose value of i differs. Swap in their value of i, re-derive derived fields and re-score: 20 deltas, and Δ_man is their mean.
- Reference class: the same deletion for every non-candidate feature, so each of the 19 features gets exactly one 20-row deletion.
- Bootstrap: resample the 20 deltas 1,000 times (fixed seed) for a 90% interval.
- Confirmed driver if the consistency sign holds AND the interval's lower bound has the claimed sign and exceeds max(τ, the reference class's 90th percentile), with τ = 0.10 × Σφ⁺ (a lender dial in config).
- Outcomes: fails on-manifold only → greyed, with its tested effect; fails both → hidden. Sufficiency: keep the confirmed reasons, set the rest to the reference; if it's no longer a denial → "depends on many small factors".
- Sensitive fields are gated the same way but are never plain reasons. Their slots go to the next candidates; shares are not renormalised. Confirmed → "Wrong or unfair?" plus an officer and auditor flag; not confirmed → officer view only.
- Only if the gate is green before H9 (otherwise it waits for S1): the fragile flag, 50 noisy re-scores, fragile if at least 10% flip.

Pass check: gate rows = 400 (+50 if the fragile flag is on). Over 100 M1 test denials: % with at least one confirmed driver (band ≥ 80%); % of candidates confirmed (band 30–70%); confirmed, greyed and hidden counts; Meena's DPD is a Confirmed driver; no sensitive field is a plain reason in any of the 100. Outside the band: report and stop. Don't turn dials.
```

### P8 · What the model saw, and the error detector
> **Who:** B · **When:** H3–9 · **Needs:** P3, P4; attribution mocked until P6 lands

```text
Implement "What the model saw" (BLUEPRINT §4.5) and the error detector (§4.6; METHODS.md).

What the model saw: fields grouped by source (bureau, application, consented statement, derived), each with its influence share from A's attribution (mocked until it lands), plus "Not collected: religion, caste, name, photo" and "Not used by this model: gender".

Error suspects:
- Rule 1: 61+ DPD on a tradeline whose EMI debits appear in the consented statement, all on time. With no match, the officer sees "can't be checked against this statement" and the applicant isn't prompted.
- Rule 2: stated income more than 3× away from statement credits.
- Rule 3: two enquiries on the same date.
- kNN anomaly: a value implausible next to the 40 most similar reference applicants.

Rank by re-score, not attribution. For each suspect: take a plausible value (rule-implied: DPD → 0, duplicate removed; otherwise the kNN median), re-derive FOIR, and re-score one row to get Δ_fix. It matters if suspicion × min(1, Δ_fix ÷ Σφ⁺) ≥ 0.15, with suspicion values from METHODS.md. If the schema has no formula for a derived field, re-score the field alone and say so in the record. Applicants never see Δ_fix; officers see exact probabilities before and after.

Pass check on the test split, labelled "designed-for": per injected type, recall among denials, and precision on each rule's firing population (genuine no-bounce late payers included); Meena's DPD flagged and "matters"; at most 4 re-scores per denial.
```

### P9 · Correct-and-re-decide, and the recourse grid
> **Who:** B · **When:** H9–12 · **Needs:** P8

```text
Implement correct-and-re-decide and the recourse grid (BLUEPRINT §4.7).

Correct and re-decide: the applicant taps "This looks wrong" on a suspect. Re-score the corrected record on the same model version, with FOIR re-derived. Output the copy code for "Would be approved once [the credit bureau / the lender] corrects this" or "Would still be declined". Bureau fields route to the lender or the credit information company; self-declared fields need a document. The record becomes the correction ticket. At most 3 re-decisions per decision.

Recourse grid, one batch of about 360 rows, FOIR recomputed: utilisation current / 50 / 30 / 10%; enquiries current or "wait 6 months"; income-proof upgrades plausible for the occupation (METHODS.md); amount 100 / 85 / 70 / 55 / 40%; tenure current, +12 or +24 months. Pick up to 3 diverse approved options, each changing at most 2 fields, shown as ranges. Jitter each 5 times; any flip back marks it "fragile". Sensitive fields never change. Search goes greedy above 6 actionable fields.

Pass check: Meena corrected → approved (print the margin); Farida gets at least one option (smaller amount or longer tenure); Arjun gets "add a bank statement" and it survives the 5× jitter; the share of test denials approvable once corrected, and with at least one option; at most 390 rows for error re-scores, the grid, option jitter and proxy flips together (count the flips once P10 lands).
```

### P10 · Proxy test and direct flip
> **Who:** B (A takes it if B is late) · **When:** H9–12 · **Needs:** M3, M5

```text
Implement the bias checks (BLUEPRINT §4.6, Bias).

- Direct flip: if the schema marks a protected attribute model_input: true, flip it, re-score, and tell the lender and the auditor. M1 and M2 don't take gender, and the screen says so.
- Screen: per-field gender AUC on the reference pool; fields with AUC ≥ 0.6 are candidates. Also fit a logistic model on all inputs and report the joint AUC; it's a warning sign for auditors if it sits well above the best single field.
- Flip: move each candidate to the other-leaning value most common among the applicant's 50 nearest neighbours (the distance ignores that field), then re-score.
- Flag only if leaving the woman-leaning value lowers denial log-odds by ≥ 0.3 AND changes the decision. Copy code: "Changing only your occupation type changes the result, and that field is closely linked to gender here. Flagged for human review. A test, not proof of discrimination."
- The auditor view says the flip is off-manifold and names the blind spots: joint proxies, OR redundancy (M5), diffuse proxies, traits not collected.
- Flags on M1 are reported as "nothing planted; the model may have learned this itself", never as false alarms.

Pass check, over home-based test denials: catch rate on M3 (designed-for); on M5 (designed-to-miss; list the R4 cases); M1 flag count (a count, not an error rate); Meena, corrected, flags on M3; Meena on M1: print whatever happens.
```

### P11 · Applicant screens in English and Tamil
> **Who:** C · **When:** H0–12 (mocks until H9) · **Needs:** P2, the reviewed templates

```text
Build the applicant screens in English and Tamil from CONTRACT.md's decision object, using the mock API until the real one lands. UI stack: [UI stack]. Fonts bundled; works offline.

Screens:
1. The decision letter.
2. Why: up to 3 reasons, each with the "Confirmed driver" badge or greyed with its tested effect. Under the first confirmed reason, the badge line: "Tested: this drove the model's result. It does not mean the record is correct."
3. Your data: one number per field, the influence share rounded to 10%, "of what separated you from applicants approved near the cut-off".
4. Wrong or unfair?: error suspects that matter, sensitive drivers, the proxy flag.
5. Fix or contest: "This looks wrong" → re-decision; tested options as ranges; one-tap grievance.

Rules: all text comes from the reviewed template file by code id plus numbers; no hard-coded prose and no LLM. On stage, Tamil sits beside English with at most 2 reasons. Applicants see ranges, never exact probabilities. No sensitive field on the Why screen. Every persona shows "synthetic applicant". Big tap targets; works at 1366×768 and on a phone.

Pass check: screenshots of every screen for Meena, Arjun and Farida in EN and TA; a check that fails if any user-facing string contains "fair", "clean", "verified", "proves" or "guaranteed", or if any template id lacks a Tamil string.
```

### P12 · Record, grievance and the officer and auditor consoles
> **Who:** C · **When:** H6–12 · **Needs:** P2, P5

```text
Implement the record and the officer and auditor views (BLUEPRINT §4.7–§4.8).

Record (JSON): input hash, model-version hash, output, reasons with their tests (interval, reference class, τ), routed sensitive drivers, error re-scores, flags, rows by step, timestamp. Canonical JSON with a SHA-256 hash chain: each record carries the previous record's hash. Replay re-scores the stored input against the recorded model version and confirms the output matches.

Grievance: one tap creates a ticket with the record attached and the real clocks: the lender's 30 days, then escalation to RBI; for credit-information errors, ₹100 per day compensation after 30 days. Never suggest the ombudsman can overturn a credit decision.

Officer console: exact values and probabilities; the error re-score before and after; the reference named; greyed and sensitive items visible.
Auditor console: the proxy test with its AUCs and flips, the off-manifold note, the blind spots, and flag counts per model.

Pass check: changing one byte of a stored record makes chain verification fail at that record; replay matches on M1; Meena's grievance arrives in the officer console with its record.
```

### P13 · Blind fixture and secret error split
> **Who:** C only · **When:** H8–10 · **Where:** C's laptop, outside the shared repo

```text
Work only in this folder; it is outside the team's repo. Never commit, push or paste anything from here into the team's sessions.

Read BLIND_SPEC.md. Its SHA-256 went to [third party] before H0: compute the hash now and confirm it equals [hash].
1. Build M4 as a wrapper over M1 that implements the spec's model defect, served on localhost through the team's HTTP adapter (the same contract as every model).
2. Make a copy of the test split with the spec's error type injected into the observed record. Save the labels here only.
3. Sanity checks: M4's approval rate and AUC against M1's; the injected error's rate and how many denials it touches.

Pass check: the adapter contract test passes against M4; the labelled split exists; nothing in this folder is tracked by git.
```

### P14 · Demo path: cached, offline, unbreakable
> **Who:** A and C · **When:** H12–14 · **Needs:** everything MUST

```text
Make the five-scene demo (BLUEPRINT §9) green and unbreakable.
- Precompute and cache every decision, re-decision, proxy run and record the demo touches: Meena on M1 and M3, Arjun, Farida, and the officer and auditor views. The demo makes zero model calls unless we switch scene 3 to "live".
- One keypress per scene falls back to the cached result.
- Fully offline: no CDN, fonts bundled, no network calls. Verify with Wi-Fi off.
- Fill [X], [N], [Y] and [k] from on-site runs only, and show each one's run id in the officer view. Never type them in by hand.
- Cold start to scene 1 in under 10 seconds on the demo laptop.

Pass check: two full click-throughs with Wi-Fi off; a list of every cached artefact with its run id; time per scene change.
```

### P15 · Blind run and scoring
> **Who:** A and B freeze; C scores · **When:** H14–17

```text
[A or B, in the repo] Freeze the engine: tag the commit "blind-freeze" and print its hash. No engine change until C publishes the score.

[C, on C's laptop] Check out the blind-freeze commit. Run it against M4, and against the secret error split, on 200 test denials. Score:
- The model defect: did the proxy test or the gate flag it, and on how many affected denials? If missed, name the mechanism.
- The error type: caught (flagged and "matters"), flagged only, or missed, with counts.
Then reveal BLIND_SPEC.md, check its SHA-256 against the hash sent before H0, and record both in eval/blind.md. Any later fix is reported pre-fix and post-fix, separately.

Pass check: eval/blind.md has the freeze commit, the hash match, the counts, and one sentence each on what was caught and what was missed.
```

### P16 · The SHOULD queue
> **Who:** whoever is free · **When:** after H14, until H19

```text
The demo path is green. Work down the SHOULD list in order, one item at a time, each behind a config flag that stays OFF for the demo unless I turn it on:
S1 fragile and unfamiliar flags (if not done) → S3 disclosure toggle and downloadable record → S4 cohort audit (Fairlearn) and EBM twin → S5 Slack-style scaffold fixture → S6 LLM polish behind a grounding check → S7 cached M2 screen.
Don't touch the engine at the blind-freeze commit until C has published the blind score. Stop at H19 wherever you are: unfinished items are cut, not merged.

Pass check, per item: P14's click-through still passes with the flag off.
```

### P17 · The numbers slide
> **Who:** B · **When:** H17–19 · **Needs:** EVAL.md, eval/blind.md

```text
Produce the numbers for the slide (BLUEPRINT §8) from the test split, using one script that writes eval/numbers.json and eval/numbers.md. Use docs/EVAL.md's definitions exactly.

Header, verbatim: "Synthetic data and fixture models. Designed-for numbers are high by construction; the blind column is the honest one. Misses in red."
Rows:
- Errors: per injected type, recall, and precision on each rule's firing population; the blind error type, caught or missed.
- Bias: M3 catch rate; M1 flags ("nothing planted"); M5 caught vs missed, with the mechanism; M4 flagged or not.
- Gate: % confirmed, greyed and hidden; sensitive drivers routed; M4 greyed rate.
- Fix, recourse, flags, cost: % approvable once corrected; % with an option; flag rates; rows p50/p95; seconds p50/p95 per adapter; M1 accuracy unchanged.
- Comprehension: n, labelled informal.
Every number carries its n and run id. Don't round away a miss. No prototype number appears anywhere.

Pass check: rerunning the script with the same seed gives the same numbers.
```

### P18 · Slide and script
> **Who:** C · **When:** H19–22 · **Where:** a chat window

```text
Attached: eval/numbers.md, eval/blind.md, our blueprint's demo (§9), the stage card and the red lines.
Draft:
1. The numbers slide exactly as §8's table: misses in red, the header verbatim, nothing that isn't in the files.
2. A 5-minute script, timed per scene, using the stage card's lines. Fill [X], [N], [Y] and [k] only from the numbers file, naming the row each comes from.
3. At most five slides besides the demo: the problem (the RBI statistic, with its source), the architecture, the numbers, the business case (assumptions labelled), the ask.
Flag every sentence that breaks a red line or claims something we didn't measure. Keep the Tamil exactly as in our templates.
```

## Any time during the build

### P19 · Diagnose before fixing
> **Who:** anyone · **When:** whenever a pass check fails

```text
Something is wrong: [the symptom, e.g. "Meena's DPD is no longer M1's top driver" or "the gate confirms 92% of candidates"]. Don't change any code yet.
1. Reproduce it with the smallest command and show the output.
2. List up to 3 hypotheses, with the evidence for and against each, from logs, row counts and intermediate values (the Owen table, the deltas, the thresholds).
3. Propose the smallest fix for the most likely one, and what it would change on the numbers slide.
Not allowed: tuning a model, threshold, τ or persona to pass a check; weakening a test; editing the expected numbers in TESTS.md. If the honest answer is "report it as a miss", say so.
Wait for my go-ahead before editing anything.
```

### P20 · Review before merge
> **Who:** a second session, never the one that wrote the code · **When:** before every merge

```text
Review the diff on branch [branch] against docs/METHODS.md, docs/CONTRACT.md and CLAUDE.md. Don't edit anything; report.
Check:
1. The math matches METHODS.md: coalition weights, Owen sums, bootstrap, τ, thresholds, the flip target, FOIR re-derivation.
2. Every model call goes through the counted socket.
3. The contract's shape is unchanged, or CONTRACT.md was updated with it.
4. Red lines: no sensitive field as a plain reason or in recourse; no banned words in copy; ranges for applicants.
5. Seeds are fixed.
6. The tests actually assert TESTS.md's numbers.
7. Nothing breaks the cached demo path.
Output blocking issues first (file and line, why, the fix), then nits. Say "safe to merge" only if nothing is blocking.
```
