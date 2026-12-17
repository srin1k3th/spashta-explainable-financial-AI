# Run the three-PC Spashta demo

Run one Python server on the host PC. All three screens share its model, application database, and live connection. The applicant and banker PCs need only a browser. Use synthetic applications on a trusted Wi-Fi LAN.

## Install on the host

If you received the Git bundle, clone the demo branch with the following command. You can also run the remaining commands from an existing checkout of `demo/spashta-lan`.

```sh
git clone --branch demo/spashta-lan /path/to/spashta-lan.bundle spashta-lan
cd spashta-lan
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-lan.txt
```

On macOS, if importing LightGBM or XGBoost reports a missing OpenMP library, install Homebrew's `libomp` and set its library path before launching.

```sh
brew install libomp
export DYLD_LIBRARY_PATH="$(brew --prefix libomp)/lib"
```

## Start the server

Generate three role passcodes and copy each passcode to the corresponding PC. Start one Uvicorn process.

```sh
export SPASHTA_MONITOR_CODE="$(python -c 'import secrets; print(secrets.token_urlsafe(18))')"
export SPASHTA_APPLICANT_CODE="$(python -c 'import secrets; print(secrets.token_urlsafe(18))')"
export SPASHTA_BANKER_CODE="$(python -c 'import secrets; print(secrets.token_urlsafe(18))')"
printf 'Monitor  %s\nApplicant  %s\nBanker  %s\n' \
  "$SPASHTA_MONITOR_CODE" "$SPASHTA_APPLICANT_CODE" "$SPASHTA_BANKER_CODE"
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 \
  python -m uvicorn api.lan:configured_app --factory --host 0.0.0.0 --port 8766 --workers 1
```

Use the host's Wi-Fi IPv4 address in place of `HOST_IP`. On macOS, check Wi-Fi network details or try `ipconfig getifaddr en0`. On Windows, use `ipconfig` to find the host's Wi-Fi IPv4 address.

| PC | Page | Passcode |
| --- | --- | --- |
| 1 | `http://HOST_IP:8766/monitor` | Monitor |
| 2 | `http://HOST_IP:8766/applicant` | Applicant |
| 3 | `http://HOST_IP:8766/banker` | Banker |

If the other PCs cannot reach the host, check the host firewall for incoming TCP 8766 and check whether the Wi-Fi isolates devices from one another. The addresses above use HTTP and are intended for synthetic data on the trusted demo LAN.

## Walk through a case

1. Sign in on all three screens. The monitor shows the number of live connections per role. Select **Train ensemble** and watch data generation, five-fold fitting, export, holdout comparison, calibration, and reference selection.
2. On the applicant screen, use the prefilled synthetic example and select **Submit application**. The banker queue updates as the score and explanations run. The monitor shows the ensemble score, SHAP and LIME diagnostics, and agreement among the top five features.
3. Reject the application on the banker screen. On the applicant screen, open **Dispute this decision** and ask the banker to review the overdue days.
4. On the banker screen, enter a review note and accept the dispute. On the applicant screen, choose **Edit and rescore**, change maximum days overdue from 75 to 0, and select **Run rescore**. Both explanation methods run again on revision 2.
5. Approve revision 2 from the banker screen. The applicant sees the new decision and can expand **Previous revisions** for the former decision and dispute. To demonstrate reconnect, take the applicant browser offline before approval and put it back online afterward. The socket recovers the current application state automatically.

The host keeps model and case history in `fixtures/out/lan.sqlite` by default. Set `SPASHTA_DB` before launch to use a different database for a fresh run. On an ordinary restart, reuse the same database, role passcodes, host address, and browser. Interrupted scores can be retried with **Edit and rescore**. A retrain activates only after export validation succeeds. Each queued score uses the model version available at the time of queuing.

KernelSHAP reports signed percentage-point contributions against a 20-record weighted reference. It samples up to 512 coalitions with a fixed seed. LIME evaluates 2,000 local perturbation rows and reports its local probability estimate, signed error and weighted R². Each method recomputes repayment burden from the inputs supplied to the 19-input ensemble. The monitor and banker see exact diagnostics. The applicant sees contribution ranges for non-sensitive fields.

## Run the checks

Use the same environment variables for thread limits and, if needed, OpenMP. The LAN integration test trains its own model and tests authorization, scoring, disputes, rescore, and recovery.

```sh
python -m pytest -q tests/v0/test_lan.py
```

To also run the legacy credit-workspace tests, rebuild their local ONNX artifact and calibration report first.

```sh
python -m fixtures.train_stack
python -m pytest -q
```
