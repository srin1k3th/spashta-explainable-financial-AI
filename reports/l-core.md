# Lane l-core: Build Reports

Last break: (time)

Append each Build Brief summary, Checkpoint and Build Report below, newest last.

Last break: 10:30 (event start). Next break due by 12:30.

## Build Report: Tasks 1–2 (11:37–12:09, H1–H2)

**Built successfully**
- Loans contract 1.0 (`docs/contracts/loans.md`): 19 inputs in 5 groups, Applicant format with bureau tradelines and statement evidence, decision object, error-to-evidence mapping. Pass checks: 17/17 (schema shape, sensitive set {occupation, age, city_tier, region_cluster}, gender not an input, FOIR hand-check EMI ₹7,344 on ₹1.5L/24m/16%, rederive matches full recompute, encode/decode round trip, both mocks validate, validator rejects sensitive reasons, >3 reasons, banned words, sensitive or >2-field fixes, non-draft packets, wrong outcome).
- Counted socket and adapters. Pass checks: 6/6 — ONNX vs joblib max diff < 1e-5; ONNX vs HTTP identical on 1,000 rows; 12,000 rows = 3 POSTs; row counts exact per decision and step; cached repeats and in-batch duplicates cost 0 rows; log-odds wrapper adds exactly 0.9.

**Not done / mocked**
- Nothing runs on the real M1 yet (L-data hasn't produced it). Mocks have illustrative numbers.

**Technical details**
- `loans/core/schema.py` `load_schema()`; `features.py` `to_model_row(applicant)` (19 raw values), `rederive(original, changed)` (FOIR from backed-out existing EMIs), `encode`/`decode` (float codes in schema order), `emi`, `existing_emi_total`; `contract.py` `validate_decision`, `validate_applicant`.
- `adapter.py`: `OnnxAdapter`, `JoblibAdapter`, `CallableAdapter`, `HttpAdapter` (≤ 5,000 rows/POST), `load_m1(dir)` (prefers m1.onnx). `http_server.py`: `make_app(adapter)`; `python -m loans.core.http_server --model <file>`.
- `counted.py`: `CountedSocket(adapter).score(X, step, decision_id) -> log-odds`, cache keyed on float32 row bytes; `rows(decision_id)`; `log`.
- Run: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests/l-core -q -p no:cacheprovider` (a global langsmith plugin is blocked by Windows Application Control).
- ONNX export checked on this laptop (scikit-learn 1.9, skl2onnx 1.21): MLP pipeline with one-hot, `options={"zipmap": False}`, float32 input, max diff 1.7e-7.

**Commits:** 2da67ff, 672e5cc, 06c6e6e, c68e45e (on lane/l-core and main).

**Next:** Task 3, attribution (reference medoids, exact group Shapley, Owen values for the top 2 groups), built against a stub model until M1 lands.
