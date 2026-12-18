# Lane l-data: Build Reports

Last break: (time)

Append each Build Brief summary, Checkpoint and Build Report below, newest last.
Session start 11:39 IST 17 Dec. No previous break recorded. The initial worktree link approval timed out, delaying the export test past 15 minutes.

## 12:07 IST · Setup Build Report

Python 3.13.12, scikit-learn 1.9.0, LightGBM 4.7.0 and skl2onnx 1.21.0 are installed. A 40-row scaled, one-hot MLP exported at opset 18. Maximum probability difference was `6.79e-8` against ONNX Runtime, below `1e-5`. The in-memory check took about 35 seconds on retry. No setup code was committed. I’ll use ONNX and repeat parity testing on M1.

## 12:06 IST · Task 1 Build Brief
P3 and SCOPE §2. Seed 42, 60k Applicants in DAG order, true logit before three bureau errors, loans/1.0 loaders, test the 40k/10k/5k/5k splits and all P3 rates. Omit optional income errors. Allow 15–25 minutes.
## 12:11 IST · Benchmark Build Brief
Independent benchmark on UCI 350, grouped 80/20 split, seed 42, exclude demographics. Compare AUC, average precision and Brier against constant risk. Keep separate from M1. Allow 5–10 minutes.

## Public benchmark Build Report

`loans/data/benchmark.py` passed 2 tests. `run()` used 24,000 training records and 6,000 held-out records with 1,328 defaults from [UCI](https://doi.org/10.24432/C55S3H). The 16-unit MLP scored **0.768 ROC AUC, 0.519 average precision and 0.139 Brier**. The constant baseline scored 0.500, 0.221 and 0.172. Identical inputs stayed together across the split. The counted adapter sent 5,815 unique rows in 23.5 ms. Total runtime was 21.97 seconds.

Run `python -m loans.data.benchmark` with the pinned archive and `xlrd`. Commit `e855b00` — `H2 [L-data] isolate UCI benchmark: held-out AUC 0.768`. No real records or fitted benchmark model were committed. This measures Taiwanese card default prediction only. Next I’ll finish the synthetic Loans generator.
## Task 1 Build Report

Five tests passed in 37.48 seconds. `python -m loans.data.generate` rebuilt 60,000 records in 20.25 seconds with seed 42. `generate.build()` computes true risk before planting errors. `api.load_split()`, `get_applicant()` and `load_labels()` read separate SQLite tables. No model rows were scored. Optional income errors were omitted.

| P3 check | Observed |
|---|---:|
| Train / test / calibration / reference | 40k / 10k / 5k / 5k |
| Default / thin file | 7.967% / 15% |
| Home-based, women / men | 30.129% / 6.051% |
| Genuine 61+ without bounce | 893/2,977, zero matches |
| Stale / genuine 61–90 | 240/2,076 = 0.116 |
| Stale rate / evidence | 0.4% / 168 of 240 |
| Closed reported open / evidence | 1% / 600 of 600 |
| Wrong card balance / evidence | 1% / 600 of 600 |

`05bb3fb` — `H2 [L-data] generate 60000 applicants: default 7.967%, stale ratio 0.116`
`6d80b6a` — `H2 [L-data] document PLFS inputs and check unique IDs without deprecation`

Run `python -m pytest tests/l-data -q -s -p no:cacheprovider` with plugin autoload disabled. Next is M1.

## 12:17 IST · Task 2 Build Brief
Train one 12-unit MLP using 40k observed rows. Check ONNX parity, calibration at 55%, SHA-256, test AUC and approval, and H3 margins with counted leave-one-out. Use the contract Meena values and an illustrative high-FOIR Farida. No tuning. Estimate 10–15 minutes.
## Task 2 Build Report

All 3 H3 tests passed in 5.89 seconds. M1 denied Meena at **+0.681 log-odds** and approved her at **−0.421** after correcting only the stale DPD. It was the top leave-one-out driver at 1.063. L-core also marked it confirmed. Farida was denied at **+0.506**. L-core greyed her FOIR reason and confirmed amount and tenure, so the broader “all reasons confirmed” story remains unmet. I made no adjustments.

`loans/data/train.py` fit the 12-unit MLP in 40 iterations and exported ONNX in 8.13 seconds. Calibration approval was 55%, test approval 54.62%, test AUC 0.7727 and threshold −3.008882. SHA-256 matched and maximum probability error was `1.004e-7`. `checks.check()` took 1.01 seconds for 10,000 test, 5,000 reference, 3 persona and 212 unique deletion rows. All three L-core decisions validated.

Run `python -m loans.data.train` once after generation, then `python -m loans.data.checks`. Commit `47f7e8e` — `H3 [L-data] freeze Bank X pipeline, personas and measured gate before fitting`. The model and data stay local in `loans/data/out/`. Next is R.
