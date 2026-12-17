# Spashta · Explain a loan decision

Run a synthetic Indian loan application through **Bank X**, inspect the reasons for a decline, and test a correction or different repayment terms on the same trained model. The applicant view is available in English and Tamil. The local officer view exposes the decision JSON and can replay a recorded score.

## Start the loan demo

From the repository root, with Python 3.11:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
PYTHON=.venv/bin/python ./app/run-loans.sh
```

Open [the backend test console](http://127.0.0.1:8767). Under **Additional backend tests and request history**, choose **Score a loan application** to edit the application fields, credit accounts, enquiries and payment records. Add or remove rows, then select **Score application**. The request JSON mirrors the form. **Test area** and **Action** also gives access to individual backend actions. **Run loan checks** exercises seven seeded cases. **Inspect** switches between source records, model inputs, reasons, evidence, proposed corrections, scenarios and audit details. The history retains the last 30 requests in the tab. The [applicant preview](http://127.0.0.1:8767/applicant) provides the English and Tamil walkthrough. The Go, bank, and optional LLM operations use the services in the LendingClub section below. On first launch the script generates seeded synthetic data and builds the 12-unit ONNX model. Subsequent launches load the saved model. The live path runs offline once dependencies are installed. For a quick preview without generating data, run `.venv/bin/python -m uvicorn app.loan_demo:app --port 8767` and choose a **Saved response** operation. Saved results are labelled in the UI.

| Try this | What you can inspect |
|---|---|
| Review Meena, then reveal the correction test | Her credit report says a payment was 61–90 days late. A dated debit on the same loan supports a dispute. Rescoring the corrected record changes the decision. Download the draft. |
| Switch to Farida | The available statements support no correction. Keep her ₹3 lakh principal and try 24 months. Compare the new monthly instalment and total interest under the demo's assumed 16% annual rate. |
| Open the officer view | Inspect the reference cohort, reason tests, uncertainty, model hash and scenario outputs. Replay a live decision against the recorded input. This local demo has no officer authentication. |

### How to test it

```sh
.venv/bin/python -m pytest -q tests
.venv/bin/python -m loans.data.checks
.venv/bin/python -m loans.eval.demo
go test -race ./...
go vet ./...
```

The Python tests with live decisions require the first-launch setup above. The generator creates 60,000 synthetic records and holds out 10,000 for testing. Applicant names, decisions, evidence and dispute packets are simulated. Files produced at runtime are under `loans/data/out/`.

### LendingClub and the local language model

The separate Go experiment queries a binary bank service, tests alternate applications and optionally passes the resulting JSON evidence to a local OpenAI-compatible model for wording selection. Its LendingClub model learns from historical **repayment outcomes on issued loans**. Bank approvals and rejections in the experiment are simulated.

```sh
# Terminal 1
go run ./cmd/mockbank
# Terminal 2. Set SPASHTA_LLM_URL and SPASHTA_LLM_MODEL for local narration.
go run ./api -addr 127.0.0.1:8765 -db /tmp/spashta-demo.sqlite
```

With the Go API and bank running, change **Simulated bank** in the console to start a training run. The standard and stricter banks apply different cutoffs to the LendingClub risk model. The scorecard uses FICO, debt-to-income and loan-to-income rules. Spashta queries 1,250 distinct synthetic applications, fits logistic regression on 1,000 replies and reports agreement on the other 250. The log shows query counts, training loss, evaluation and activation. The successful bank/model pair stays active for the lifetime of the Go API process. Failed runs preserve the last working pair. Edit the five fields in **Loan application** and click **Score and explain**. The same screen shows the bank reply, surrogate prediction, decision JSON, and explanation for the signed assessment.

Open [the LendingClub experiment](http://127.0.0.1:8765/?model=lendingclub). Its deterministic explanation also works without an LLM. The primary research demo above uses model-tested English and Tamil explanations.

## Research and reports

- **Agents:** read `AGENTS.md` first. Claude Code loads it through `CLAUDE.md`; Codex reads it directly.
- **Scope, lanes, hour plan:** `docs/SCOPE.md` (the final build). Loans green by H10, Recommendations by H13, all three by H16.
- **Progress:** each lane's Build Reports are in `reports/`.

## What's in docs/

| Path | Contents |
|---|---|
| `SCOPE.md` | The final build: three flows, lanes, hour plan, 90-second pitch spine, do-not-claim list (replaces SCOPE v6.2) |
| `PERSONAS-FEATURES.md` | One persona per flow (Meena, Selvi, Irfan), with real-world sources |
| `PITCH.md` | The pitch on the five Cs (why, clarity, conviction, competency, character), competition, judge Q&A |
| `PROPOSALS.md` | Ideas noted but **not approved**; don't build from it without your human's go |
| `contracts/` | One contract per flow, frozen at H2 (written by each flow's owner) |
| `BLUEPRINT.md` | v6.1: the Loans methods, numbers, gate, evaluation, red lines. SCOPE wins where they differ |
| `MASTER-PROMPTS.md` | Task prompts P2–P20, written for Loans (P0 is replaced by `AGENTS.md`) |
| `Spashta-XAI-guide.pdf` | XAI primer, Loans architecture, judge Q&A, for humans |
| `Spashta-Temenos-context.pdf` | How to talk to the Temenos judge (Part A), and the research brief on Logical Glue and Temenos XAI (Part B) |
| `research/` | Research reports and their notes (recommendations and fraud XAI; the final-build decision; Logical Glue and Temenos) |
| `background/` | Ideation dossier PDF, final judge verdict, event facts, prototype lessons (history; prose only, no prototype code) |
