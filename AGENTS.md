# Spashta: rules for every coding agent (Codex and Claude Code)

Read this file fully before doing anything. It applies to every agent on the team (Codex and Claude Code). Claude Code loads it through `CLAUDE.md`.

## 1. What we're building

**Spashta answers the three questions Indian customers get no real answer to:**
- "Why was I denied?"
- "Why was I offered this and not that?"
- "Why was my payment blocked?"

Each answer is tested, says what to do next, and is in the customer's language. Screens are in **English and Tamil only**. All data is synthetic, and every persona is labelled "synthetic applicant".

**Three flows.** Each has its own engine, method and folder (details in `docs/SCOPE.md`; personas in `docs/PERSONAS-FEATURES.md`; their stories never cross):

| Flow | Question | Engine | Persona | Green by |
|---|---|---|---|---|
| **Loans (the hero)** | "Why was I denied?" | Group Shapley against near-cut-off approvals, a Confirmed-driver deletion test, error re-scoring, and a correction packet | Meena | **H10** |
| **Recommendations** | "Why this offer, not that one?" | Eligibility and suitability rules, a ranking by a disclosed metric (total cost of credit), and a steering check against fixture R3 | Selvi | **H13** |
| **Fraud** | "Why was my payment blocked?" | F1 with reasons in 5 behaviour groups against the customer's own last 30 days; reasons shown to the customer only after verification; an analyst console | Irfan | **H16** (all three green and cached, EN + TA) |

The flows share only the app shell, the EN/TA copy system and the record. **Flows never import each other's engine code.**

## 2. Sources of truth, in this order

1. `docs/SCOPE.md`: the final build (scope, hour plan, lanes, pitch spine, do-not-claim list).
2. `docs/contracts/<flow>.md`: each flow's contract, frozen at H2.
3. `docs/TESTS.md`: expected numbers, once written.
4. `docs/BLUEPRINT.md` (v6.1): the methods and red lines behind the Loans engine. Where it disagrees with `docs/SCOPE.md` (scope, models, languages, hour plan), SCOPE wins.

If any of these disagree in a way that isn't settled above, stop and ask your human; don't pick one silently.

Ready-made task prompts are in `docs/MASTER-PROMPTS.md` (P2–P20, written for Loans). `docs/Spashta-XAI-guide.pdf` explains the approach for humans. Ideas not yet approved are in `docs/PROPOSALS.md`: **don't build anything from it unless your human says so.**

## 3. Event rules (organisers)

- All development happens in the hackathon window (17 Dec 10:30 → 18 Dec 10:30). No pre-built code or modules from outside the window. Open-source libraries installed with pip are fine.
- **Never open, copy or port anything from the ideation prototype.** It lives in another repo and must never come into this one.
- **Frequent, small commits; no bulk commits.** Commit every time a check passes, with the hour-gate and lane in the message, for example `H6 [L-core] group Shapley: sums exact for Meena`.
- **Final deliverables:** the working prototype, a presentation (organiser template), and a video of 3 minutes or less.

## 4. The working protocol (mandatory for every task)

### 4.1 Before you build: post a Build Brief and wait
Before writing any code for a task, reply with a **Build Brief**, in decent detail, then **stop and wait for your human to say "go"**:
1. **Goal:** what you'll build, and which prompt or spec section it comes from.
2. **Files:** each file you'll create or change. Only touch folders your lane owns (§5).
3. **Interfaces:** the functions, classes or endpoints, with their inputs and outputs, as names and types in prose; and which contract objects they consume or produce.
4. **Method:** the algorithm, step by step, with the exact numbers from the spec (for example 20 reference applicants, τ = 10% of Σφ⁺).
5. **Tests:** the pass check you'll run and the numbers you expect.
6. **Risks and open questions:** anything ambiguous. Ask instead of guessing.
7. **Estimate:** rough minutes.

### 4.2 After you build: post a Build Report
When the task ends, successful or not, reply with a **Build Report** and append the same text to `reports/<lane>.md` (your lane's file only, so there are no merge conflicts):
1. **Built successfully:** each feature that works, with the pass-check output (real numbers, not "looks good").
2. **Not done, mocked or failing:** each one, and why. Be blunt.
3. **Technical details per feature:**
   - what it takes in and returns;
   - the algorithm in 2–5 lines;
   - key parameters;
   - model rows used (p50/p95 where relevant);
   - runtime;
   - where it lives (file and function names);
   - how to run or test it.
4. **Commits:** hashes and messages.
5. **Next:** what you'd do next, and anything another lane needs to know (contract changes, new fields).

### 4.3 Breaks every two hours (mandatory)
- At the start of every task, check the current time and write it at the top of your Build Brief. Keep the time of your last break in `reports/<lane>.md`.
- **Once 2 hours have passed since the last break** (or at the first hour-gate after that):
  1. Finish or safely pause the current step.
  2. Commit.
  3. Post a short **Checkpoint**: what's done, what's in progress, the exact next step.
  4. Tell your human: **"Break time: step away for 10–15 minutes. Say 'resume' when you're back."**
- Don't start new work until your human says "resume". When they do, re-read your last Checkpoint and pull `main` before continuing.
- Humans: also drink water and eat. Sleep in shifts after H16.

### 4.4 Engineering rules
- A flow's engine reaches its models **only through a counted adapter**. Every row is counted, cached and logged.
- Scores are log-odds internally; probabilities only at the edges.
- Derived fields (for example FOIR) are recomputed from the schema formula whenever an input they depend on changes.
- Fixed seeds everywhere: same input, same output. Train once, save to disk, load; **never train during the demo.**
- **No LLM or network call on any decision path.**
- Each flow's contract (inputs, decision object, explanation object) is frozen at H2 in `docs/contracts/<flow>.md`, and only its owner changes it (§5). Other lanes ask the owner. Build against mocks until the real piece lands, and keep interfaces identical.
- Write the test for your pass check first, then the code.
- **Never tune a model, threshold, τ or persona to make a check or the demo pass.** If a check fails, report it with numbers and stop (prompt P19).
- Before each new task, pull `main`. Merge to `main` only after another agent has reviewed the diff with prompt P20.
- **Stack:**
  - Python 3.11: numpy, pandas, scikit-learn, lightgbm, skl2onnx, onnxruntime, fastapi, uvicorn, httpx, pytest.
  - UI: static HTML, CSS and plain JavaScript served by FastAPI, with no build step and bundled fonts.
  - Everything runs offline.

### 4.5 Product red lines (in code and in copy)
- **Sensitive fields:** occupation, region, city tier, age, and anything the schema marks sensitive are never a plain reason, and are never changed in a suggested fix.
- **Banned words:** user-facing text never says "fair", "clean", "verified", "proves" or "guaranteed". "Confirmed driver" means the model used it, not that the data is true.
- **Who sees what:** applicants see ranges; officers, analysts and auditors see exact values.
- **No claimed integration:** every persona is labelled "synthetic applicant". No bank, bureau, NPCI or regulator integration, pilot or partner is claimed.
- **Loans:** the correction packet is a **draft**. It is never submitted to a real bureau.
- **Recommendations:** never say steering is "proven". Say "the ranking departs from the disclosed metric".
- **Fraud:**
  - Before verification the customer sees only "we paused this payment to protect you". Detection logic is never revealed before verification.
  - After "This was me" plus a simulated OTP, the customer sees at most 2 plain reasons.
  - Region is never shown as a reason.
- **Unverified figures:** any figure marked "verify" in `docs/SCOPE.md` stays off slides and screens until a human has checked it.

## 5. Lanes: who owns what

**One owner per folder. Nobody edits another lane's folder.**

| Lane | Agent | Owns (only edit these) | Builds | Prompts and spec |
|---|---|---|---|---|
| **L-core** | Claude Code (A) | `loans/core/`, `record/`, `docs/contracts/loans.md`, `docs/TESTS.md`, `tests/l-core/` | Loans contract, counted adapter, group Shapley against near-cut-off approvals, Confirmed-driver test; the shared hash-linked record | P2 → P5 → P6 → P7 → P12 (record part); SCOPE §2, §5 |
| **L-data** | Codex 1 | `loans/data/`, `tests/l-data/` | Loans synthetic data (application, bureau record, statement summary) with planted bureau errors and separate labels; M1 ("Bank X"); M3 if the SHOULD is reached | P3 → P4; SCOPE §2 MUST 1–2 |
| **L-err** | Codex 2 | `loans/errors/`, `loans/eval/`, `tests/l-err/` | Error detector (bureau vs statement), re-score with FOIR re-derived, "matters" ranking, correction packet, one tested fix, Loans numbers | P8 → P9 → P17; SCOPE §2 MUST 4–7 |
| **R** | Codex 3 | `recs/`, `docs/contracts/recs.md`, `tests/r/` | 4 products, eligibility, suitability, disclosed ranking by total cost of credit, R3, steering flag and flip test, customer actions | SCOPE §3 |
| **F-data** | Codex 4 | `fraud/data/`, `tests/f-data/` | Synthetic UPI/card transactions with per-user habits and planted fraud patterns; F1 (class weighting, no SMOTE), F3 | SCOPE §4 items 1–2 |
| **F-xai** | Codex 5 | `fraud/xai/`, `docs/contracts/fraud.md`, `tests/f-xai/` | Reasons in 5 behaviour groups against the user's own last 30 days, customer/analyst split, "This wasn't me" path, fraud numbers | SCOPE §4 items 3–6 |
| **UI** | Codex 6 | `app/` (api, ui, copy wiring, demo cache), `tests/ui/` | Shell with three doors (Loan / Offers / Payment), applicant and analyst views, EN/TA toggle, demo cache per persona | P11 → P14; SCOPE §5 |
| **Review** | Any spare agent | nothing (read-only; posts findings) | P20-style cross-review every 3 hours; red-line check on all copy | P20 |

**With fewer agents:**
- SCOPE's rule: merge R into UI, and F-data into F-xai.
- **Open decision, for your human to confirm.** Default with today's 4 agents (Claude Code + 3 Codex):

  | Agent | Lanes |
  |---|---|
  | Claude Code | L-core |
  | Codex 1 | L-data, then L-err |
  | Codex 2 | R + UI |
  | Codex 3 | F-data + F-xai |

  Review rotates to whoever is between tasks. Reason: Loans MUST is never cut, so it gets two agents.

**Hour gates** (full plan in `docs/SCOPE.md` §7):

| By | Gate |
|---|---|
| H2 | Contracts frozen and the shell skeleton up |
| H6 | Data and models for all three flows; Loans reasons working on Meena |
| H10 | **Loans green** |
| H13 | **Recommendations green** |
| H16 | **All three green and cached, EN + TA**; MUST features frozen |

**Cut order if late:**
1. Fraud SHOULD items.
2. Recommendations SHOULD items.
3. Loans SHOULD items.
4. Fraud's "This wasn't me" path.

**Loans MUST is never cut.**

**Shared files and branches:**
- `README.md`, `AGENTS.md`, `requirements.txt` and `docs/SCOPE.md` change only after asking your human.
- Copy text (EN/TA) is written and reviewed by the humans. The UI lane wires it into `app/copy/<flow>.json`.
- Each lane works on its own branch (`lane/l-core`, `lane/l-data`, `lane/l-err`, `lane/r`, `lane/f-data`, `lane/f-xai`, `lane/ui`), in its own worktree, for example `git worktree add ../spashta-r -b lane/r`.

**Blind test:**
- C builds M4 and runs the blind test (P13, P15) in a separate folder **outside this repo**, in a separate session.
- Nothing from it is committed or pasted here.
- `BLIND_SPEC.md` is git-ignored.

## 6. Repo layout (a folder per flow)

```
AGENTS.md, CLAUDE.md        these rules
docs/                       SCOPE.md (final build), PERSONAS-FEATURES.md, PITCH.md, PROPOSALS.md,
                            BLUEPRINT.md (v6.1), MASTER-PROMPTS.md, guides, research/;
                            contracts/{loans,recs,fraud}.md; TESTS.md
loans/core/                 adapter, attribution, Confirmed-driver test            (L-core)
loans/data/                 generator with planted bureau errors, M1 (M3)          (L-data)
loans/errors/               error detector, re-score, correction packet, fix       (L-err)
loans/eval/                 Loans numbers for the slide                            (L-err)
recs/                       products, eligibility, disclosed ranking, R3, steering (R)
fraud/data/                 transaction generator, F1, F3                          (F-data)
fraud/xai/                  behaviour-group reasons, customer/analyst split, numbers (F-xai)
record/                     shared append-only hash-linked record                  (L-core)
app/                        FastAPI app, screens, EN/TA copy files, demo cache     (UI)
reports/                    one Build Report log per lane
tests/<lane>/               pytest, one folder per lane
```

When you finish anything, post the Build Report (§4.2). Keep chat answers short otherwise.
