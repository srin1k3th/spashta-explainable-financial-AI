# Lane r: Build Reports

Last break: (time)

Append each Build Brief summary, Checkpoint and Build Report below, newest last.
## 12:07 IST 17 Dec | Build Brief
Session start 11:39 IST. Freeze recs/1.0 first for H2. Implement SCOPE §3 items 1–4 after Loans. Test eligibility, suitability, cost, R3 +0.9, Selvi flip, ties and empty orders. Allow 3 + 15 minutes.
## Task 3 Build Report and handoff

All 16 R tests passed in 0.06 seconds. For Selvi, `recs/engine.py` ranks MSME, personal and gold by total cost. The card fails the amount rule. R3 puts gold first at ₹40,635.69 versus ₹26,952.67 for MSME, a **₹13,683.02** difference. `flip_test()` changed only occupation and moved MSME first.

`recommend(profile)` returns the four rule results and both eligible orders. R3 adds 0.9 to gold’s negative cost-to-principal ratio for home-based applicants. Across 1,000 runs, p50/p95 were 0.143/0.447 ms for ranking and 0.302/0.891 ms for the flip. The flip scored 3 original rows and 1 additional row. Run `python -m pytest tests/r -q -s -p no:cacheprovider` with plugin autoload disabled.

`238006a` — `H2 [R] freeze recs/1.0 rules, cost and flip interfaces`
`88df8c0` — `H2 [R] calculate amortised costs and count R3 scores for eligible products`
`482719c` — `H2 [R] Selvi ranking and occupation flip: INR 13683.02 above disclosed first`

I’m handing `lane/r` to Codex 2 for customer actions, the cohort flip and UI explanation. Product terms and Selvi’s financial details are illustrative. No Fraud work has started.
