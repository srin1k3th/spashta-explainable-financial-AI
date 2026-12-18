# Spashta · Transparent AI for financial decisions

**K! Hacks 4.0 Finals · Fintech track · Team cokegng**

Banks already use AI to decide who gets a loan, which offer they see and which payment gets paused.
What customers rarely get is an answer they can understand, check and act on. Spashta is an
explanation layer that sits on top of a bank's model and answers three questions:

- **"Why was I denied?"** Reasons that are tested against the model, a repayment change that would actually work, and a way to dispute a wrong credit record.
- **"Why this offer and not that one?"** Offers ranked by a disclosed cost, with a check for when the order departs from it.
- **"Why was my payment paused?"** A paused payment the customer can confirm or report, with the reasons shown to the bank.

Every "no" comes with a reason, a next step and a person at the bank. All data is synthetic, every
applicant is a synthetic applicant, and no real bank, credit bureau or payments network is connected.

---

## Architecture

One Python server runs on a host PC. Three browsers connect to it over the LAN: the applicant, the
banker and a monitor screen for the audience. Each has its own sign-in and its own live WebSocket channel.

```mermaid
flowchart LR
    subgraph Customer["Customer side"]
        A["Applicant screen<br/>/applicant<br/>English · Tamil"]
    end

    subgraph Bank["Bank side"]
        B["Banker console<br/>/banker<br/>queue · workbench · disputes ·<br/>payments · risk book · reports"]
        AU["Auditor<br/>record replay · tamper check"]
    end

    M["Monitor screen<br/>/monitor<br/>live training · diagnostics ·<br/>connections"]

    subgraph Server["Spashta server (FastAPI, api.lan)"]
        AUTH["Sign-in<br/>password + one-time code<br/>signed sessions per role"]
        HUB["Live hub<br/>/ws/applicant · /ws/banker · /ws/monitor<br/>role-filtered snapshots, reconnect"]
        API["Loan workflow<br/>quote · KFS · consents · sign ·<br/>decide · dispute · rescore · accept"]
        Q["Scoring queue<br/>(worker, pins model version)"]
    end

    subgraph Engines["Explanation and check engines"]
        GS["Group Shapley over 5 data groups<br/>+ deletion test (τ = 10%)"]
        SL["KernelSHAP + LIME<br/>diagnostics"]
        ERR["Record-error detector<br/>bureau vs statement → rescore"]
        REC["Repayment options<br/>amount / tenure grid + robustness"]
        OFF["Offers + Programs<br/>disclosed ranking · fit reasons"]
        FR["Payment review<br/>4 behaviour signals"]
    end

    subgraph Models["Models (trained once, loaded from disk)"]
        S["Credit stack (ONNX)<br/>XGBoost + LightGBM + MLP<br/>logistic meta-learner"]
        L["Logistic challenger"]
        T["Training worker<br/>5-fold fit → ONNX export → check → activate"]
    end

    DB[("SQLite<br/>cases · revisions ·<br/>hash-linked record ·<br/>archived models")]

    A -- "apply · dispute · confirm payment" --> AUTH
    B -- "review · decide · reply" --> AUTH
    M --> AUTH
    AUTH --> API
    API --> Q --> GS & SL & ERR & REC
    API --> OFF & FR
    GS & SL & ERR & REC --> S
    API -. compare .-> L
    T --> S
    API --> DB
    Q --> DB
    DB --> AU
    API --> HUB
    HUB -- "own cases only" --> A
    HUB -- "all cases, exact values" --> B
    HUB -- "everything, incl. training" --> M
```

### A loan, end to end

1. **Applicant** picks a synthetic profile, gets a live quote with an all-in APR, reads the Key Fact Statement, grants versioned consents and signs with a one-time code.
2. The **scoring queue** scores it on the active credit stack (the model version is pinned at queue time) and runs the explanations: group Shapley with the deletion test, KernelSHAP, LIME, the record-error checks and repayment options.
3. The **banker** sees the case arrive live, with the model signal kept separate from the bank's decision, exact values, confirmed reasons, evidence and a comparison with the logistic challenger. Only the banker approves or rejects.
4. If declined, the **applicant** sees plain reasons as ranges, which repayment terms were checked, any record that looks wrong, and a draft correction letter (PDF). They can dispute, and the dispute becomes a conversation with the banker.
5. The banker accepts the dispute or applies the supported correction, and the case is **rescored as a new revision**. Earlier revisions stay viewable and replayable.
6. If approved, the applicant accepts the offer with a separate code; the cooling-off period is shown.
7. Every step is appended to the **hash-linked record**; the auditor can replay a decision on its archived model and run a tamper check.

The **monitor** shows all of this live, plus model training milestones and explanation diagnostics.

---

## What's built, and why it matters

### People stay in the loop
- **The customer is never left in the dark.** A decline comes with plain reasons, a repayment change that was actually re-scored, and a way to challenge it.
- **A human makes every final call.** The model gives a signal; the banker approves, rejects, accepts a dispute or releases a payment, and the decision is recorded under their role.
- **Disputes are a conversation,** not a form that disappears. Both sides see the same thread, live.
- **Programs for you → Ask an officer.** A suggested product comes with why it fits and what must be disclosed, and ends with a consultation rather than an auto-sale.

### Good for the customer and the bank
- **Record errors cost both sides.** A loan shown open after it was closed, or a wrong overdue count, can decline a good borrower. Spashta compares the bureau record with statement evidence, re-scores the corrected record, and flags only corrections that change the outcome.
- **Repayment options that work.** Amount and tenure alternatives are scored on the same model and checked on 5 slightly varied copies, so the bank doesn't suggest a change that barely passes.
- **Risk book for the bank.** Low / Watch / High bands on the held-out book, with reasons, so the bank can support a borrower early instead of waiting for a default.
- **Clear costs.** Live quote with fees in the APR, Key Fact Statement, withdrawable consents and a cooling-off period, modelled on RBI's Digital Lending Directions.

### Explainable AI, tested
- **Contrastive reference.** The applicant is compared with 20 weighted reference applicants near the approval cut-off, answering "what separates me from someone who was approved".
- **Exact group Shapley** over five data groups (credit history, income and work, statement, loan request, profile), with a feature-level split inside the top group.
- **Deletion test on every reason.** A reason counts as confirmed only if removing it lowers the score by at least 10% of the positive contributions.
- **KernelSHAP and LIME as cross-checks.** KernelSHAP (up to 512 coalitions, fixed seed) and LIME (2,000 perturbations, with its local fit R²) run on the same model. The monitor shows how far their top features agree, and the model report measures repeatability.
- **Model comparison.** The stacked model is compared with a logistic challenger per case and on the held-out book.

### Sensitive fields are never a reason
- Profile fields (age, occupation, city tier, region) are never shown as a plain reason and never changed in a suggested fix. Applicants see ranges for non-sensitive fields only; bankers and the monitor see exact values.
- The offer-ranking audit checks whether the order of offers departs from the disclosed metric.

### Payment review
- A paused payment shows the customer only that it was paused to protect them. The bank sees the point breakdown across four behaviour signals: unusual amount, first-time recipient, new device and recent attempts.
- The customer confirms ("This was me", with a code) or reports it; the banker releases or blocks it. Both sides update live.

### Security
- **Sign-in:** password plus a browser-bound one-time code (expires in 3 minutes, single use); separate codes for signing and for accepting an offer.
- **Sessions:** HMAC-signed, HttpOnly, SameSite=Strict cookies per role; idle timeouts; access history.
- **Isolation:** a customer only sees their own applications; tests cover cross-account access and code replay.
- **Headers:** Content-Security-Policy and related protections on every page.
- **Integrity:** model files are hashed and archived per version; a retrain activates only after its ONNX export is checked against the native model; decisions are appended to a hash-linked record with replay and a tamper check.

### Live three-screen demo
- Applicant, banker and monitor on three PCs, each on its own WebSocket channel with role-filtered data.
- Training runs in a background worker and streams real milestones: data generation, 5-fold fit, ONNX export, holdout comparison, calibration, reference selection.
- A dropped connection recovers the current state automatically.

---

## Models

| Model | What it is | Role | Held-out result (10,000 synthetic applicants) |
|---|---|---|---|
| **Credit stack** | XGBoost + LightGBM + MLP, logistic meta-learner, 5-fold stacking, exported to ONNX | The bank's live scorer | ROC AUC 0.624, approves 55.5% |
| **Logistic challenger** | Logistic regression on the same 19 inputs | Comparison only | ROC AUC 0.624, approves 55.2% |
| MLP alone | One hidden layer (24 units) | Reference point | ROC AUC 0.564 |

Training uses 40,000 synthetic records, with 10,000 held out for testing and 5,000 for calibration
(seed 17). The ONNX export matches the native model to within 2.5 × 10⁻⁷. Figures are from
`eval/stack.json`; the synthetic data is noisy by design, so AUCs are modest.

Two models with almost the same accuracy can still decide differently for individual applicants,
which is why each explanation is computed on the exact model version that made the decision.

---

## Run it

On the host PC, with Python 3.11:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-lan.txt
python -m uvicorn api.lan:configured_app --factory --host 0.0.0.0 --port 8766 --workers 1
```

Then open `http://HOST_IP:8766/applicant`, `/banker` and `/monitor` on the three PCs.
Passcodes, environment variables and a full walkthrough (loan, dispute, rescore, payment review)
are in [`docs/RUN-LAN.md`](docs/RUN-LAN.md).

Tests:

```sh
python -m pytest -q tests/v0/test_lan.py   # LAN integration: auth, scoring, disputes, rescore, recovery
python -m fixtures.train_stack && python -m pytest -q   # full suite
```

---

## Repository layout

| Path | Contents |
|---|---|
| `api/lan.py` | The three-role LAN server: sign-in, WebSocket hub, loan workflow, training |
| `api/loan/` | Applicant signing and banker review routes, analysis (group Shapley, risk book, model report), offers, programs, session security |
| `api/credit.py`, `api/explanations.py` | ONNX credit model access; KernelSHAP and LIME |
| `api/fraud.py`, `api/auth.py` | Payment review; password and one-time-code sign-in |
| `api/lan_ui/` | Applicant, banker and monitor screens (plain JS, English and Tamil) |
| `engine/` | Record-error detection, corrections, recourse search, hash-linked record |
| `data/credit.py` | Seeded synthetic credit data (amounts in INR) |
| `fixtures/` | Stack training and ONNX export, seeded test cases |
| `eval/` | Measured model and explanation results |
| `tests/` | Python tests and browser checks |
| `docs/` | Scope, contracts, pitch, research, run guides (see below) |
| `reports/` | Build reports from each lane |

### docs/

| Path | Contents |
|---|---|
| `RUN-LAN.md` | How to run and walk through the three-PC demo |
| `SCOPE.md` | The final build: three flows, lanes, hour plan, pitch spine, do-not-claim list |
| `PERSONAS-FEATURES.md` | One synthetic persona per flow (Meena, Selvi, Irfan) |
| `PITCH.md` | The pitch, competition and judge Q&A |
| `contracts/` | Loans and recommendations contracts |
| `BLUEPRINT.md` | Methods, numbers and red lines behind the loans engine |
| `PROPOSALS.md` | Ideas noted but not built |
| `research/`, `background/` | Research notes and event background |

`reports/` holds each lane's build reports. Lanes L-core, L-data, L-err, R and UI built an earlier
engine on the `main` branch; their reports are kept here as the record of that work.

---

## Limitations

- **Synthetic data only.** No real customers, credit bureau records or bank statements were used. Results on real data may differ.
- **No real integration.** No bank, credit bureau, payments network or regulator is connected, and none is claimed as a partner.
- **Correction letters are drafts.** Nothing is sent to a bureau; document requests and replies stay inside the demo.
- **Our own models.** Tested on models we trained ourselves, not a production bank model.
- **Payment review is rule-based** on fixed synthetic scenarios, not a trained fraud model.
- **Risk book uses application-time data;** there is no month-by-month repayment history.
- **Checks flag, people decide.** The ranking and sensitive-field checks surface cases for review; they don't settle whether discrimination happened.
- **One-time codes are simulated** on screen; no SMS is sent. The demo runs over HTTP on a trusted LAN.
