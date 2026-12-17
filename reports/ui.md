# Lane ui: Build Reports

Last break: (time)

Append each Build Brief summary, Checkpoint and Build Report below, newest last.

## Go loan demo · trained model and local LLM

- Replaced live fixture scoring with an embedded logistic model. The reproducible Python trainer fits 8,000 synthetic applications and evaluates 2,000 held-out applications. Held-out accuracy was 76.3% and log loss was 0.485. Go scores the exported coefficients directly.
- Meena used six distinct model rows. Original risk was 77.88% and corrected risk was 34.12% against a 50% threshold. A lower requested amount and lower monthly debt improved the estimate but did not cross the threshold. The reasons use fixed one-feature comparisons in this prototype.
- Added an input form and separate explanation endpoint. Go signs the computed JSON and sends the verified decision facts to a local DeepSeek R1 Distill Qwen 14B model through LM Studio. The response selects approved English or Tamil phrasing. The template fallback preserves the result if the model is unavailable or sends an invalid response.
- Live LLM requests succeeded in English and Tamil. Browser checks covered the trained rejection, an alternate synthetic application, and correction ticket replay. The original fixture ticket also replayed after the upgrade. Race tests, vet, and JavaScript syntax checks passed.
- Run the scorer with `go run ./api -addr 127.0.0.1:8765 -db ../spashta-first-slice.sqlite`. Add `-llm-url http://127.0.0.1:1234/v1 -llm-model spashta-explainer` for the loaded local model. Regenerate the model with `python3 loans/data/train_credit.py`.
- Work is on `spashta-go-review`. Implementation commits are `61607fe` and `f859dfd`. The model and evaluation use synthetic data. The reference-cohort attribution suite and lender integrations remain outside this prototype.

## LendingClub benchmark · browser test mode

- Added `/?model=lendingclub`, a USD input form, expandable decision JSON, and a signed handoff to the local explainer. Test inputs are constructed for the demo. The Meena mode still scores and replays separately.
- Trained logistic regression on 25,512 resolved individual 2014–2016 LendingClub loans from DePaul's public samples. The 3,306-loan 2017 holdout had ROC AUC 0.6623. The illustrative 25% cutoff caught 257 of 750 charge-offs and flagged 460 of 2,556 fully paid loans. Predictor inputs are FICO midpoint, annual income, DTI, requested amount, and term. The label comes from final repayment status of issued loans.
- The 662-FICO demo returned 59.59% estimated charge-off risk, compared with 58.26% after testing a $16,000 request and 56.67% after testing 28% DTI, each changed separately. The edited browser example with FICO 800, income $100,000, DTI 10%, amount $20,000, and term 36 months returned 4.55%. The browser displayed the actual local LLM wording and the matching decision JSON.
- The versioned model artifact stores aggregate metrics, checksums, and synthetic parity vectors. No historical case rows are committed. Go/Python score parity, edited inputs, missing DTI, signed explanation wiring, race tests, and vet passed.
- Regenerate with `PYTHONDONTWRITEBYTECODE=1 python3 loans/data/train_lendingclub.py ../lendingclub` after saving the four DePaul samples as `2014.csv` through `2017.csv`. Implementation commits `c772b44` and `fd9b052`.

## Yes/No simulated bank · separate process and learned model

- `go run ./cmd/mockbank -addr 127.0.0.1:8766` serves a binary-only `POST /v1/decision`. The LendingClub-trained bank weights are embedded only in the simulator, and the Spashta API has no production dependency on that package.
- The learner's independent generated dataset uses all five demo application fields. `PYTHONDONTWRITEBYTECODE=1 python3 loans/data/train_bank_surrogate.py --bank-url http://127.0.0.1:8766 --labels ../lendingclub/bank-queries.jsonl` sends 1,250 requests. The first 1,000 replies train the learner and 244 of 250 held-out replies matched its predictions.
- Spashta sends the original application, then runs up to six targeted probes after No. It retains a one-variable check per available field before ranking the remaining comparisons with the learner. The only changes are to loan amount, term, and DTI. The demo's original 60-month application got No and a term-only change to 36 months got Yes. The LLM explanation cited that observed flip. Browser JSON, the literal bank response, outage handling, and the test suite were checked.
- The demo runs at `/?model=lendingclub` on port 8765 with `-bank-url http://127.0.0.1:8766`. The two processes run locally. For a separate machine, build `./cmd/mockbank`, deploy it to the selected host, and point Spashta to that HTTPS origin. This endpoint scores test applications.
- Implementation commits `04fcad7` and `273e421`.

## Bank explanation · observed comparisons and next steps

- The explanation leads with the fewest tested changes that flipped the answer. An observed Yes that already requires fewer changes removes redundant suggestions. Different trade-offs remain available when their individual changes differ.
- The example shows a 60-month No beside the 36-month Yes with the same $15,000 request, FICO, income, and DTI. Principal divided by term is $250.00 versus $416.67 per month before interest and fees. The separate $9,000 and 10.95% DTI probes still returned No, and the page shows each comparison.
- The initial English/Tamil explanation renders from observed results while local phrasing selection runs. The browser's **Try these inputs** action loaded the verified scenario and submitting it returned Yes. A separate four-probe rejection displayed that every tested variation returned No.
- The bank supplies binary decisions, so the explanation describes counterfactual evidence; no internal policy reason is inferred. Browser comparison, live English LLM wording, the Tamil initial view, Go race tests and vet passed. Implementation commits `641ba1b` and `6a19c76`.

## Integrated loan demo

The Bank X application uses the trained ONNX model with the five-group attribution and deletion tests. The new local UI exposes two synthetic applicants, adjustable amount and term, evidence-based correction, a downloadable dispute draft, repayment scenarios, model JSON and counted audit replay. English and Tamil views share the same decision. Saved examples are labelled and available without model setup. Start with the command in README.md.

On the seeded synthetic test split, model AUC was 0.7727 and approval was 54.62%. The separate evidence detector found 233 of 248 planted discrepancies with zero false positives. Its 15 misses were late-payment cases. Reproduce using python -m loans.data.checks and python -m loans.eval.demo. These results apply to the generator. External blind testing and human Tamil review are pending.

The integrated Python test suite passed 66 tests. Go race tests and vet passed. Chrome exercised both decisions, Tamil, the dispute download, loan-term changes and audit replay. The local officer view is intended for a trusted demo machine.

Implementation commits: 14bcaf4, d663550, 33c6f85. Separate P20 review cleared the core integration at 33c6f85.

## Build Report: security, online application, programs for you (H8–H9, 17 Dec)

**Built successfully (tests/ui: 28 passed, 16 s)**
- Two-factor sign-in (`app/security.py`): ID + password (PBKDF2) then a 6-digit code (180 s, 3 tries, single use); lockout after 5 failures in 15 min; separate customer and bank sessions (`sp_c`, `sp_b`); idle sign-out (10 / 15 min); roles come from the session; customers can read only their own records; access log; CSRF header; security headers; ONNX model hash checked before every decision.
- Online personal-loan application (`app/apply.py`): prefilled from the record, sensitive fields locked, live quote with all-in APR, versioned consents that can be withdrawn, signing and acceptance by code, live decision, KFS on approval, bank list of applications. Tested end to end in the browser (SPA-261217-0001 approved).
- Programs for you (`app/programs.py`): 6 synthetic programs (RD, FD, credit-builder card, personal, gold, consolidation). Eligibility rules; fit is additive (weight × strength / maximum), and a program needs one of its core signals; deletion test per signal; guard: no new loan when EMIs take ≥ 50% of income. Sensitive fields are never read (test: changing age, occupation, city tier, region or gender gives the same output). On 400 applicants, 1,035 of 1,059 suggested programs have at least one confirmed signal.
- Consults: the customer asks an officer → `/api/consults` queue → the officer sees exact signals, talking points with the customer's numbers, what must be disclosed, a do-not-pitch flag, and records an outcome (officer only). Customer sees ranges and plain reasons only.

**Not done**
- Fraud xai is not connected to sign-in yet (its endpoints only require a session). Tamil copy is a draft that needs native review.

**Commits:** 2711c76, 4040046, f5cdb19, d9e6fec

## Build Report: default risk, explained (bank console, H9, 17 Dec)

**Built (tests/ui: 31 passed)**
- `app/risk.py` + "Default risk" in the bank console (`#/b/risk`, `#/b/risk/<id>`, link from the workbench). Staff only; customers get 401.
- Model check on the held-out test split (10,000 labelled synthetic borrowers, 7.8% defaulted): AUC 0.773, Brier 0.0612, calibration by decile (top decile 33.6% predicted vs 33.7% actual).
- Bands tied to the cut-off (4.7%): Low < cut-off 3.0% actual (5,462), Watch to 3x 7.2% (3,338), High ≥ 14.1% 31.2% (1,200). k = 3 picked after viewing k = 2/3/4; all were rising (disclosed in the code).
- Why: exact group Shapley vs low-risk repayers (lowest-risk quarter of the refpool, 20 medoids, seed 7), Owen values in the top group; swap test per group (confirmed if log-odds drop ≥ 10% of Σφ⁺), with band after the swap. Validation on 60 Watch/High borrowers (seed 42): top reason confirmed 100%, same top reason with a second reference draw (seed 8) 98.3%; ~2,500 rows, 27 ms p50 / 97 ms p95.
- Officer actions only from non-sensitive drivers: top group fields with ≥ 5% share, plus the strongest single-field swap in other confirmed groups. Support only (reminder, tenure, counselling).
- Profile group and occupation: hidden from officers and analysts; auditors see the value and a review flag if it is a confirmed driver. Suspected record errors are shown as "risk may be overstated".

**Not done:** no time-based (post-disbursal) behaviour data exists, so this scores the application-time record, not repayment months.

## Build Report: three-PC live demo (H9–H10, 17 Dec)

**Built (tests/ui: 38 passed; live check in the browser)**
- Routes: `/applicant` → customer app, `/banker` → bank console, `/monitor` → new audience screen (`#/monitor`). Server binds 0.0.0.0 for the LAN.
- `app/hub.py`: WebSocket `/ws?app=&since=`; cookie session required (4401), Origin must match Host (4403); customers get only events with their own applicant_id; staff and the new read-only `MON-401` monitor role get all. hello + snapshot, replay of missed stored events by seq (up to 2,000), dedupe, 15 s pings with session re-check that does not count as activity, slow consumers dropped (they reconnect and replay). Producers in worker threads publish via call_soon_threadsafe; one sender task per socket.
- `app/live.py` + `app/train_job.py`: training runs in a spawned process (not the server's GIL or loop), M1's exact pipeline with partial_fit per epoch; per-epoch train/val loss, val AUC, Brier, ETA relayed as transient updates; start/done/failed stored. Analyst/auditor only, one at a time, cancellable. Live run: 40 epochs in 16 s, candidate AUC 0.774 vs live M1 0.773 on 10,000 held-out rows; never deployed.
- Explanation metrics: each loan decision and default-risk view stores its measured ms, model rows, confirmed and stable results; monitor shows p50/p95 (live: default risk 75 / 100 ms, 3,655 rows p50).
- Client (`core.js`): WebSocket replaces 1.5 s polling, backoff reconnect with since=last seq, 40 s watchdog, falls back to polling after 4 failed connects; live dot in the top bar. Models page has the training panel.
- CSP connect-src now allows ws/wss on the same host only (host header validated).

**Notes:** AGENTS "never train during the demo" is kept in spirit: the candidate never touches decisions. `websockets` must be installed on the server PC (it is here); `requirements.txt` not changed without asking.
