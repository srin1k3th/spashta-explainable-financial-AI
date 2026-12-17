# Run the Spashta v0 demo

From the repository root, use Python 3.11. Install the dependencies once with `python -m pip install -r requirements-v0.txt`. Start the application with `VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m uvicorn api.main:app --host 127.0.0.1 --port 8766`. Open http://127.0.0.1:8766. The four applicant journeys run locally, including model fitting and scoring. The first visit trains a seeded fixture and caches its analysis for the process lifetime.

Select a synthetic applicant, switch languages, inspect the grouped contributions and test a correction or request a grievance. Selvi can request the business loan separately. Irfan's first demo code is 246810, and the additional correction code is 135790. The staff demo code is 864200. These visible codes simulate the authentication steps in the offline demo. Staff can inspect the local SQLite event chain and numeric diagnostics.

Run `python -m pytest -q -p no:cacheprovider tests` for the component and integration checks. The browser smoke test uses Playwright and the system Brave browser. With the server on port 8766, run `python tests/v0/browser_check.py`.

The four guided examples use five normalized input groups per domain and seeded logistic fixtures. Evidence and proposed corrections in the four stories are fixture inputs. Each group has a single input, so within-group and group attribution coincide. The fraud fixture uses a peer reference pool. The credit H3 benchmark is a separate 19-input experiment with M1 and M2. Its measurements belong to the benchmark. The public demo uses local-session correction limits and stores its event database in the OS temporary directory.

The launch page now opens the editable officer credit workspace. It runs the saved 19-input credit stacking ensemble in ONNX format, with repayment burden computed from the 18 entered inputs. Use “Four guided examples” to reach the earlier bilingual fixtures. The officer workspace currently uses English. Rebuild the default ensemble with `python -m fixtures.train_stack`; on this Mac, set DYLD_LIBRARY_PATH to the sklearn/.dylibs directory inside the Python environment so LightGBM can load its OpenMP runtime.

The credit stack combines XGBoost, LightGBM and a scaled MLP with a logistic meta-learner trained on five out-of-fold prediction sets. The training script publishes the model in fixtures/credit-stack.onnx and the calibration threshold, file digest and held-out evaluation in eval/stack.json. Restart the server after a rebuild. The live workspace check is `python tests/v0/browser_credit.py`.

### Explain an application with SHAP and LIME

Score the application from the credit workspace to see the primary SHAP explanation and an independent LIME comparison. Edit an input and use **Re-score application**. Both explanations and the decision receipt are regenerated for the submitted values. The previous score stays available for comparison.

Kernel SHAP uses 512 sampled coalitions of the 18 entered fields and a weighted background of 20 representative synthetic approvals near the cutoff. Default probability is the target. Contributions in percentage points add to the difference from the reference probability. The service recomputes repayment burden from each synthetic combination. Contributions depend on this background and feature substitutions.

LIME samples 2,000 perturbations using a distribution fitted to a fixed 5,000-record subset of the training split. Its condition weights describe a local linear approximation. The panel shows the approximation at the application, the difference from the ensemble score, weighted R² on the sampled perturbations, and features shared by the two top-five lists. Low R² indicates limited local fidelity. Both methods use the same frozen ensemble. Sensitive-field terms appear under officer review.

Run `python -m pytest -q tests/v0/test_local_explanations.py` for reconciliation and repeatability. With the server running, `python tests/v0/browser_credit.py` checks that editing clears stale panels and re-scoring changes both visible explanations.
