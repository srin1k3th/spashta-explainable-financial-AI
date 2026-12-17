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
