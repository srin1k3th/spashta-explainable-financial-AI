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

## Build Report: Tasks 3–5 (12:10–12:16, H2)

**Built successfully**
- Attribution (`loans/core/attribution.py`). 8/8 checks: reference = 20 weighted k-medoids from the closest 10% of approvals (pool_size ≈ 10% of approvals; every medoid approved and near the cut-off); on an additive stub, group Shapley and Owen values equal the closed form to 1e-9; on a stub with interactions, groups sum to v(N) − v(∅) and each top group's Owen values sum to its group value (1e-9); rows: level 1 ≤ 2 × 640 (with the rerun), Owen ≤ 16 × (2^k − 2) × 20 per top group, total ≤ 15,360; second-draw rerun reports top-group agreement.
- Confirmed-driver gate (`loans/core/gate.py`). 4/4 checks: exactly 400 rows without cache (19 × 20 deletions + 20 sufficiency); no sensitive field as a reason over 5 denials; a strong driver (DPD) confirmed while an inert feature has Δ = 0 and isn't confirmed; deterministic.
- Engine entry point (`loans/core/explain.py`, `Engine`). 2/2: explained denials validate against the contract; works from an Applicant record.
- Shared record (`record/chain.py`). 2/2: chain verifies; a one-byte change fails at that record (seq 1); Loans replay matches on the recorded model and refuses a different version.

**Not done / mocked**
- Everything is tested on stub models and a random reference pool. Nothing has run on M1 yet: L-data hasn't produced the generator or M1 (its first commit is a UCI benchmark). The H9 band checks (≥ 80% of denials with a confirmed driver; 30–70% of candidates confirmed) and Meena's real reasons wait for M1.
- Fragile flag (S1) not built. Officer/auditor views are Phase 2 (UI).

**Technical details**
- `build_reference(pool, pool_scores, threshold, n_medoids=20, seed, frac=0.10)` → `Reference(medoids, weights, pool_size, seed, threshold)`. Gower-style distance (numeric |Δ|/sd, categorical mismatch), k-means++ seeding, alternating k-medoids.
- `attribute(sock, x, ref, decision_id, rerun_reference)` → `Attribution(group_values, v_empty, v_full, sum_positive, top_groups, owen, shares, loo, rows, reference, rerun_*)`. v(S) = weighted mean over medoids of log-odds with x on S. FOIR is a player in `loan_ask` and is not re-derived inside coalitions (interventional).
- `run_gate(sock, x, attribution, ref, pool, threshold, decision_id, tau_frac=0.10)` → `Gate(reasons, sensitive_routed, sufficiency, deletions, tau, flags)`. Donors: 20 nearest pool rows on all other features whose value of i differs; FOIR re-derived when income, amount or tenure is swapped; bootstrap 1,000×, 5th–95th percentile; bar = max(τ, P90 of non-candidate Δs).
- `Engine(sock, pool, threshold)`, `Engine.from_m1()`, `explain(x, applicant_id)`, `explain_applicant(applicant)`; decision includes an `officer` block (contract 1.0.1).
- `RecordChain(path).append(body)`, `.verify()`, `.find()`; `loans_entry(decision, x)`; `replay_loans(record, adapter)`.
- Runtime on stubs: about 0.1–0.3 s per explained denial in-process.

**Next:** run the engine on M1 as soon as L-data lands (Meena's reasons, the H9 band over 100 denials, rows p50/p95, seconds), then Phase 2: the app.

## Checkpoint (12:16)
- Done: Tasks 1–5 (contract, socket, attribution, gate, record), all on main. 39/39 checks.
- In progress: nothing.
- Exact next step: when `loans/data/out/m1.*` and the refpool split exist, run `Engine.from_m1()` on Meena and 100 test denials; then start the app shell in `app/`.
- Break: 12:16–12:30.
