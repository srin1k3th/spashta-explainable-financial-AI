# Recommendations contract (recs/1.0)

Frozen at H2. Codex 1 owns the MUST engine until handover to Codex 2.
All rates, fees, rules and scaling are illustrative synthetic fixtures.
No loan application is submitted. No imports from other flows.

## Input

`recs.engine.recommend(profile: dict) -> dict` accepts the JSON shape in
`recs/selvi.json`. Required fields are applicant_id (nonempty str),
synthetic_applicant (true), age (integer years), monthly_income, amount
(positive integer INR), gold_value (nonnegative integer INR), months
(positive integer), business_months (nonnegative integer), occupation
(home_based or shop_based or salaried or gig), purpose (business or personal),
and willing_to_pledge (bool). Display metadata is ignored. No gender input is needed.
Invalid inputs raise ValueError. Selvi Arumugam (synthetic applicant), 29,
Coimbatore, runs a home bakery and requests INR 200000 for an oven for 24 months.

## Rules and arithmetic

IDs are stable. All require age 21–65 and a tenor of 6–60 months (card 6–24).
Failed rule codes are age, months, monthly_income, amount, gold_value,
business_months and purpose. All failures are kept. Suitability codes are
advisory and never remove eligible products.

| id | annual rate | fee INR | additional hard rules | warning if applicable |
|---|---:|---:|---|---|
| gold | 18% | 1000 | amount <= 75% of gold_value | pledge_declined if unwilling |
| personal | 16% | 2000 | income >= 30000, amount <= 10 times monthly income | business_use for business purpose |
| msme | 12% | 1000 | business purpose, business_months >= 12, amount <= 500000 | short_business_history if < 24 months |
| card | 30% | 500 | income >= 20000, amount <= 100000 | long_card_tenor if > 12 months |

Treat the card as a fixed instalment plan. For monthly r = annual rate / 12,
EMI = amount * r / (1 - (1+r)^(-months)). Cost = months * unrounded EMI
minus principal plus the one-time fee. Round EMI and total cost independently
to paise, half up. Sort eligible offers by increasing cost, then ID.
R3 sorts by descending score = -cost_inr / amount, with +0.9 only for gold
when occupation is home_based. Break ties by ID. Flag any order difference,
including below first place. Extra cost compares first offers only.

## Output for the engine and auditor

`recommend` returns contract_version ("recs/1.0"), applicant_id,
synthetic_applicant (true), metric ("total_cost_of_credit"), amount, months,
offers (list of all four objects), disclosed_order and shown_order
(eligible ID lists), steering_flag (bool) and extra_cost_inr (number or null
when empty). Each offer has id, apr_pct, fee_inr, emi_inr, total_cost_inr,
eligible, failed_rules (list of codes), suitable and suitability_warnings
(list of codes). Empty orders have no flag. Exact amounts are for staff.
The UI maps codes to reviewed EN/TA copy and ranges for applicants.

`recs.engine.flip_test(profile: dict) -> dict` reruns R3 with only occupation
changed (home_based to shop_based, otherwise to home_based). Returns
original_top, flipped_top (IDs or null), top_changed (bool). Auditor only.
This is a fixture diagnostic, never a suggested change. Describe the flag as
"the ranking departs from the disclosed metric". Customer actions, cohort
runs and UI explanation formatting belong to the next phase.
