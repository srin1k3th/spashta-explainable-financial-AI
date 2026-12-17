# Loans contract (loans/1.0)

**Owner:** L-core (Claude Code). Only L-core changes this file or `loans/core/`. Other lanes ask the human to relay a change. Frozen at H2 on 17 Dec; changes after that are additive and logged at the bottom.

**Code that enforces it:**
- `loans/core/schema.json` (the fields)
- `loans/core/schema.py` (`load_schema()`)
- `loans/core/features.py` (`to_model_row`, `rederive`, `encode`, `decode`, `emi`, `existing_emi_total`)
- `loans/core/contract.py` (`validate_decision`, `validate_applicant`)

**Examples:** `loans/core/mocks/` (`applicant_meena.json`, `decision_meena.json`, `decision_farida.json`). The mocks have `"mock": true` and illustrative numbers.

**Running the tests on the shared laptop:** a global pytest plugin is blocked by Windows, so run

```
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest tests/<lane> -q -p no:cacheprovider
```

(PowerShell: `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` first.)

---

## 1. The 19 model inputs (`schema.json`)

| Group (Owen union) | Inputs |
|---|---|
| `credit_history` | credit_vintage_months, max_dpd_12m, active_loans, card_utilisation_pct\*, enquiries_6m\* |
| `income_work` | occupation†, monthly_income, income_proof\*, work_tenure_months |
| `bank_statement` | avg_monthly_balance, emi_bounces_6m, income_regularity, months_with_lender |
| `loan_ask` | loan_amount\*, loan_tenure_months\*, foir_after_loan (derived) |
| `profile` | age†, city_tier†, region_cluster† |

\* = actionable (with grid levels in the schema). † = sensitive: never a plain reason, never changed in a fix.

- **Gender** is recorded on the Applicant (`"F"`/`"M"`) but is **never a model input**. Only the bias tests use it.
- **Encoding:** a model row is a float array of the 19 inputs, **in the order of `features` in `schema.json`**.
  - Categoricals (occupation, income_proof, region_cluster) and the ordinal `max_dpd_12m` are integer codes, equal to the index in `levels`.
  - `max_dpd_12m` levels: `0, 1-30, 31-60, 61-90, 90+` → codes 0–4.
  - `city_tier` is its number.
  - Models do any one-hot encoding inside their own pipeline.
  - Use `features.encode(rows)` and `features.decode(X)`. Never hand-roll the order.
- **FOIR (derived):** `(existing_emi_total + emi(loan_amount, loan_tenure_months, 16% APR)) / monthly_income`.
  - `existing_emi_total` is the sum of EMIs on **open non-card** tradelines. It's bureau detail, not an input.
  - The 16% APR is a labelled assumption (`constants.new_loan_apr`).
  - Whenever income, amount, tenure or existing EMIs change, FOIR is re-derived. Two ways:
    - `features.to_model_row(applicant)` from a full Applicant (L-err does this after a correction);
    - `features.rederive(original_row, changed_row)`, which backs existing EMIs out of the original row (for deletion tests, the fix grid and jitter).
- **How bureau inputs are computed from the detail** (`to_model_row`):

  | Input | Computed as |
  |---|---|
  | `max_dpd_12m` | Max `dpd_bucket_12m` over **all** tradelines, open or closed |
  | `active_loans` | Open tradelines that aren't credit cards (max 8) |
  | `card_utilisation_pct` | Outstanding ÷ limit over open cards × 100; 0 with no card |
  | `enquiries_6m` | Enquiries dated within 182 days up to `as_of` (2026-12-01), max 12 |

## 2. Applicant (one person's full record)

```
applicant_id         str
synthetic_applicant  true                       (always)
display_name         str, optional              e.g. "Meena (synthetic applicant)"
gender               "F" | "M"                  never a model input
as_of                "YYYY-MM-DD", optional     default schema as_of
application          occupation, monthly_income, income_proof, work_tenure_months,
                     loan_amount, loan_tenure_months, age, city_tier, region_cluster
bureau
  credit_vintage_months
  tradelines[]       tradeline_id, kind (gold_loan | personal_loan | consumer_durable | two_wheeler |
                     msme_loan | credit_card), status (open | closed), sanctioned, outstanding, emi,
                     credit_limit (cards; else null), dpd_bucket_12m (0-4), late_month ("YYYY-MM" | null),
                     opened, closed
  enquiries[]        date, lender
statement            (consented, AA-style, 6 months)
  months_covered[], avg_monthly_balance, emi_bounces_6m, income_regularity, months_with_lender,
  monthly_credits[6]
  emi_debits[]       tradeline_id, month, amount, on_time      (EMI debits seen per tradeline)
  loan_closures[]    tradeline_id, month, amount               (closing payment seen)
  card_statements[]  tradeline_id, month, closing_balance      (card balance seen)
```

**How each planted error appears (SCOPE §2).** The observed bureau record is wrong; the statement contradicts it. Labels are kept separately by L-data.

| Error | Observed (bureau) | Contradicting evidence (statement) | Input it moves |
|---|---|---|---|
| Stale late payment | a tradeline with `dpd_bucket_12m = 3` and a `late_month` | `emi_debits` for that tradeline and month, `on_time: true` (70% of cases; otherwise no match, so the error can't be checked) | `max_dpd_12m` |
| Loan closed but reported open | `status: open`, `outstanding > 0`, `emi > 0` | a `loan_closures` entry for that tradeline | `active_loans`; FOIR through `existing_emi_total` |
| Wrong outstanding amount | `outstanding` much higher than true | `card_statements` closing balance (cards), or the EMI schedule (loans) | `card_utilisation_pct`, or FOIR |
| Income missing a zero (optional) | `application.monthly_income` 10× too low | `monthly_credits` | `monthly_income`, FOIR |

**L-data's loader** (`loans/data/api.py`):
- `load_split(name)`: a DataFrame with the 19 input columns, `applicant_id`, `gender` and `default` (true label). The name is one of `train`, `test`, `calib`, `refpool`.
- `get_applicant(applicant_id)`: the Applicant dict.
- `load_labels()`: the error labels, with columns `applicant_id`, `error_type`, `tradeline_id`, `field`, `true_value`, `observed_value`.
- M1 and its metadata: `loans/data/out/m1.onnx` (or `m1.joblib`) and `loans/data/out/m1_meta.json`, which holds `threshold_prob`, `threshold_logodds`, `sha256` and `approval_rate_calib`.

## 3. Model adapter (built by L-core, Task 2)

- **Interface:** `predict_proba(X: float array (n, 19)) -> p_default (n,)`, plus `version_hash: str` and `schema`.
- **Implementations:** ONNX in-process, joblib in-process, and HTTP batch (at most 5,000 rows per POST).
- **The engine never calls a model directly.** It calls `loans.core.counted.CountedSocket.score(X, step, decision_id) -> log-odds` (adapters in `loans/core/adapter.py`; `load_m1()` loads M1 from `loans/data/out/`; serve any model with `python -m loans.core.http_server --model <file>`). That counts rows per decision and step, caches identical rows and logs every batch.
- **Steps:** `level1`, `owen`, `gate`, `errors`, `fix`, `proxy`, `replay`.
- **Scores are log-odds of default internally.** Denied iff `score_logodds >= threshold_logodds`.

## 4. Decision object (one explained decision; JSON)

| Field | Type | Filled by |
|---|---|---|
| `contract_version` | `"loans/1.0"` | L-core |
| `decision_id`, `applicant_id` | str | L-core |
| `synthetic_applicant` | true | L-core |
| `mock` | bool | whoever builds it |
| `model` | `{name, label, version_hash}` | L-core |
| `threshold_logodds`, `score_logodds`, `prob_default`, `margin_logodds` | float. `prob_default` and exact values are **officer/auditor only** | L-core |
| `outcome` | `"denied"` \| `"approved"` | L-core |
| `reference` | `{name: "approved applicants nearest the cut-off", pool_size, n_medoids: 20, seed}` | L-core |
| `group_values` | `{group: φ}` for all 5 groups (log-odds) | L-core |
| `sum_positive` | Σφ⁺, the sum of positive group values | L-core |
| `reasons[]` (≤ 3, non-sensitive) | `rank, feature, group, direction ("toward_denial"), code_id, phi, share_exact (φ/Σφ⁺), share_rounded (to 0.1), status ("confirmed" \| "greyed"), test {consistency_ok, delta_mean, ci90 [lo, hi], ref_class_p90, tau}` | L-core |
| `sensitive_routed[]` | `feature, phi, status, flag_for_review` (officer/auditor; "Wrong or unfair?") | L-core |
| `sufficiency` | `{still_denied: bool}`, or null | L-core |
| `error_suspects[]` | `suspect_id, rule_id, rule_version, field, tradeline_id, observed, plausible, evidence_refs[], evidence_status ("supports" \| "missing" \| "conflicting"), suspicion (0–1), delta_fix, matters_score, matters (≥ 0.15), redecision {outcome, score_logodds} or null` | **L-err** |
| `correction_packet` | `{draft: true, entry, evidence_refs, effect_of_fix, route ["lender", "credit bureau"], clock_days, clock_note}`, or null | **L-err** |
| `fix` | `{changes [≤ 2 actionable, non-sensitive {field, from, to}], outcome, valid_for_model_version}`, or null | **L-err** |
| `flags[]` | str codes, for example `no_error_found`, `fragile`, `many_small_factors` | both |
| `rows_by_step` | `{step: rows}` | L-core (from the socket) |
| `record_hash` | str, or null until recorded | L-core (record) |
| `officer` | officer/auditor detail, never shown to applicants: `owen`, `loo`, `top_groups`, `v_empty`, `rerun_top_group`, `rerun_agrees`, `deletions` (per feature: `delta_mean`, `ci90`, `n_donors`), `tau`, `seconds`, `feature_values` | L-core |

**Rules that `validate_decision` enforces:**
- At most 3 reasons, and no sensitive field as a reason.
- `share_rounded` is a multiple of 0.1.
- The outcome agrees with score vs threshold.
- A re-decision appears only when `evidence_status` is `supports`.
- The correction packet is a draft.
- A fix changes at most 2 actionable, non-sensitive fields and names the model version.
- No banned words (fair, clean, verified, proves, guaranteed) in any string.
- **Text:** decision objects carry **codes and numbers, not prose**. The screens turn `code_id`s into English/Tamil via the copy files. `code_id` format: `<feature>.<up|down>.<bucket>`, for example `max_dpd_12m.up.61-90`.

## 5. Change log
- 1.0 (17 Dec, H1): first freeze.
- 1.0.1 (17 Dec, H2, additive): `officer` block; `sensitive_routed[].status` is `confirmed` or `not_confirmed` and carries its `test`. Engine entry point: `loans.core.explain.Engine` (`Engine.from_m1()`, `explain_applicant(applicant)`).
