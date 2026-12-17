# Spashta: rules for every coding agent (Codex and Claude Code)

Read this file fully before doing anything. It applies to all four agents on the team: 3 Codex and 1 Claude Code. Claude Code loads it through `CLAUDE.md`.

## 1. What we're building

**Spashta** is a model-agnostic explanation layer for black-box financial decisions. It calls a model only through batched `predict_proba` (or a per-product score) and a `schema.json`. For each decision it returns:
- up to 3 tested reasons (Confirmed driver, or greyed);
- the data the model saw, with an influence share;
- error suspects ranked by re-score;
- a proxy-bias test;
- tested fixes, plus correct-and-re-decide;
- a one-tap grievance and a hash-chained record.

Screens are in English and Tamil (Hindi later). All data is synthetic and every persona is labelled "synthetic applicant".

**Domains, in order** (details in `docs/SCOPE.md`; personas in `docs/PERSONAS-FEATURES.md`: Meena for loans, Selvi for recommendations, Irfan for fraud, Aravind for the limit cut. Their stories never cross):
1. **Credit decision:** "Why was my loan denied?" Meena is the hero. Green by **H10**.
2. **Product recommendation:** "Why was I offered product A and not B?" Green by **H10**.
3. **Fraud detection:** "Why was my payment blocked?" After H10.
4. **Risk assessment** (an existing customer's credit line cut after an at-risk flag): after H10.

**The engine never names a domain field.** Everything comes from `schema.json`. One engine, many schemas.

## 2. Sources of truth, in this order

`docs/TESTS.md` (expected numbers, once written) → `docs/SCOPE.md` (scope, hour plan, lanes) → `docs/CONTRACT.md` → `docs/BLUEPRINT.md` (v6.1: methods, numbers, red lines). If they disagree, stop and ask your human; don't pick one silently. Ready-made task prompts are in `docs/MASTER-PROMPTS.md` (P2–P20). `docs/Spashta-XAI-guide.pdf` explains the approach for humans.

## 3. Event rules (organisers)

- All development happens in the hackathon window (17 Dec 10:30 → 18 Dec 10:30). No pre-built code or modules from outside the window. Open-source libraries installed with pip are fine.
- **Never open, copy or port anything from the ideation prototype** (it lives in another repo; it must never come into this one).
- **Frequent, small commits; no bulk commits.** Commit every time a check passes, with the hour-gate and lane in the message, for example `H6 [A] Owen values: sums exact for Meena`.
- **Final deliverables:** the working prototype, a presentation (organiser template), and a video of 3 minutes or less.

## 4. The working protocol (mandatory for every task)

### 4.1 Before you build: post a Build Brief and wait
Before writing any code for a task, reply with a **Build Brief**, in decent detail, then **stop and wait for your human to say "go"**:
1. **Goal:** what you'll build, and which prompt or spec section it comes from.
2. **Files:** each file you'll create or change. Only touch folders your lane owns (§5).
3. **Interfaces:** the functions, classes or endpoints, with their inputs and outputs, as names and types in prose; and which contract objects they consume or produce.
4. **Method:** the algorithm, step by step, with the exact numbers from the spec (for example 20 medoids, 640 rows, τ = 10% of Σφ⁺).
5. **Tests:** the pass check you'll run and the numbers you expect.
6. **Risks and open questions:** anything ambiguous. Ask instead of guessing.
7. **Estimate:** rough minutes.

### 4.2 After you build: post a Build Report
When the task ends, successful or not, reply with a **Build Report** and append the same text to `reports/<lane>.md` (your lane's file only, so there are no merge conflicts):
1. **Built successfully:** each feature that works, with the pass-check output (real numbers, not "looks good").
2. **Not done, mocked or failing:** each one, and why. Be blunt.
3. **Technical details per feature:** what it takes in and returns; the algorithm in 2–5 lines; key parameters; model rows used (p50/p95 where relevant); runtime; where it lives (file and function names); how to run or test it.
4. **Commits:** hashes and messages.
5. **Next:** what you'd do next, and anything another lane needs to know (contract changes, new fields).

### 4.3 Breaks every two hours (mandatory)
- At the start of every task, check the current time and write it at the top of your Build Brief. Keep the time of your last break in `reports/<lane>.md`.
- **Once 2 hours have passed since the last break** (or at the first hour-gate after that), finish or safely pause the current step. Commit, post a short **Checkpoint** (what's done, what's in progress, the exact next step), then tell your human: **"Break time: step away for 10–15 minutes. Say 'resume' when you're back."**
- Don't start new work until your human says "resume". When they do, re-read your last Checkpoint and pull `main` before continuing.
- Humans: also drink water and eat. Sleep in shifts after H14 (see `docs/SCOPE.md`).

### 4.4 Engineering rules
- Engine modules reach models **only through the counted socket**. Every row is counted, cached and logged.
- Scores are log-odds internally; probabilities only at the edges. Derived fields (for example FOIR) are recomputed from the schema formula whenever an input they depend on changes.
- Fixed seeds everywhere: same input, same output.
- **No LLM or network call on the decision path.**
- Build against the mocks in `docs/CONTRACT.md` until the real piece lands; keep interfaces identical. Only **lane A** changes the contract. Other lanes ask A.
- Write the test for your pass check first, then the code.
- **Never tune a model, threshold, τ or persona to make a check or the demo pass.** If a check fails, report it with numbers and stop (prompt P19).
- Before each new task: pull `main`. Merge to `main` only after another agent has reviewed the diff with prompt P20.
- Stack: Python 3.11; numpy, pandas, scikit-learn, lightgbm, skl2onnx, onnxruntime, fastapi, uvicorn, httpx, pytest (fairlearn and interpret for stretch goals). UI: static HTML, CSS and plain JavaScript served by FastAPI, no build step, fonts bundled. Everything runs offline.

### 4.5 Product red lines (in code and in copy)
- A sensitive field (occupation, region_cluster, city_tier, age, or anything the schema marks sensitive) is never a plain reason, and is never changed in recourse.
- User-facing text never says "fair", "clean", "verified", "proves" or "guaranteed". "Confirmed driver" means the model used it, not that the data is true.
- Applicants see ranges; officers and auditors see exact values.
- Every persona is labelled "synthetic applicant". No claimed bank, bureau or regulator integration.
- Fraud screens show reasons only after the user verifies ("This was me"), and only as ranges (so they don't tip off fraudsters).

## 5. Lanes: who owns what

| Lane | Agent | Person | Owns (only edit these) | Prompts, in order |
|---|---|---|---|---|
| **A** | Claude Code | A | `contract/`, `engine/socket/`, `engine/attribution/`, `engine/gate/`, `engine/bias/`, `docs/CONTRACT.md`, `docs/TESTS.md` | P2 → P5 → P6 (binary and ranking-difference targets) → P7 → P10 proxy and steering test; then fraud reference and D4 schema |
| **B1** | Codex 1 | B | `data/`, `fixtures/` | P3 → P4 (H3 checks) → product terms + R1/R3 → fraud generator + F1/F3 → D4 data and model |
| **B2** | Codex 2 | B | `engine/errors/`, `engine/recourse/`, `eval/` | P8 → P9 (binary, plus "offered B if…") → fraud verify mode → D4 recourse → P17 numbers |
| **C** | Codex 3 | C | `ui/`, `api/`, `engine/record/`, `copy/` | P11 → marketplace and "Why not B?" screens → P12 → P14; fraud and D4 screens after H10 |

The full hour plan is in `docs/SCOPE.md` §6. **D1 (loan) and D2 (recommendation) must be green and cached by H10.**

- Shared files (`README.md`, `AGENTS.md`, `requirements.txt`, `docs/SCOPE.md`) change only after asking your human.
- Each lane works on its own branch (`lane/a`, `lane/b1`, `lane/b2`, `lane/c`). B runs two agents in two worktrees: `git worktree add ../spashta-b2 -b lane/b2`.
- **Blind test:** C does P13 and P15 in a separate folder **outside this repo**, in a separate session. Nothing from it is committed or pasted here. `BLIND_SPEC.md` is git-ignored.

## 6. Repo layout

```
AGENTS.md, CLAUDE.md    these rules
docs/                   BLUEPRINT.md (v6.1), SCOPE.md (v6.2 scope + hour plan), MASTER-PROMPTS.md, XAI guide PDF; CONTRACT.md, TESTS.md (lane A)
contract/               schema and decision types (lane A)
engine/                 socket, attribution, gate (A) · errors (B1) · recourse, bias (B2) · record (C)
data/, fixtures/        generators and fixture models (B1)
api/, ui/, copy/        FastAPI app, screens, EN/TA templates (C)
eval/                   numbers for the slide (B2)
reports/                one Build Report log per lane
tests/                  pytest, one folder per lane
```

When you finish anything: post the Build Report (§4.2). Keep chat answers short otherwise.
