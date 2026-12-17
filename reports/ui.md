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
