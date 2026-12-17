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
