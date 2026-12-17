# Three-PC live demo

One server, three screens, all live. Everything is synthetic.

| PC | Open | Sign in as | Shows |
|---|---|---|---|
| Applicant | `http://<server-ip>:8780/applicant` | a customer from "Demo accounts" (e.g. `A40055`) | the customer app |
| Banker | `http://<server-ip>:8780/banker` | `OFF-101` officer, `ANL-201` analyst or `AUD-301` auditor | the bank console |
| Monitor | `http://<server-ip>:8780/monitor` | `MON-401` (read-only, its own sign-in) | both sides live, training, explanation metrics |

Password for every demo account: `Spashta@2026`. The one-time code shows on screen (simulated; no SMS).

## Run

On the server PC:

```powershell
python -m uvicorn app.server:app --host 0.0.0.0 --port 8780
```

Find its address with `ipconfig` (IPv4 on the Wi-Fi adapter). The first time, Windows Firewall asks
whether Python may accept connections on private networks: allow it. All three PCs must be on the same network.
Needs the `websockets` package (installed with uvicorn's standard extras; `pip install websockets`).

## WebSocket routes (one per screen, each with its own sign-in)

| Route | Session | Receives |
|---|---|---|
| `/ws/applicant?since=N` | customer app (`sp_c`) | events about the customer's own record only |
| `/ws/banker?since=N` | bank console (`sp_b`): officer, analyst, auditor | all case events, training progress |
| `/ws/monitor?since=N` | monitor (`sp_m`): `MON-401` only | everything: case events, training, explanation metrics, connected screens |

`since=-1` starts from now; a number replays the missed stored events after it. The monitor account
cannot sign in to the bank console, and bank staff cannot open the monitor route.

## What happens live

- Each screen holds one WebSocket on its own route, authenticated by its own sign-in cookie.
- Drop the network or restart the server: screens show "Reconnecting…", come back with backoff, and replay
  every event they missed (by sequence number). A reloaded monitor gets the current training state at once.
- Banker PC, Models page (analyst or auditor): "Train a candidate now". A separate process retrains M1's exact
  pipeline epoch by epoch; the monitor shows real loss and AUC per epoch, then candidate vs live M1 on 10,000
  held-out borrowers. The candidate is never deployed; decisions keep using the hash-checked M1 file.
- Every explanation (loan decisions, default-risk views) records its measured time, model rows and test results;
  the monitor shows p50/p95 time, rows, share of reasons confirmed and stability on rerun.

## Suggested script (3 minutes)

1. Applicant PC: apply for a personal loan; sign with the code. Monitor: "applied online: approved/denied".
2. Banker PC: open the decision, then Default risk for the same customer. Monitor: explanation time and rows.
3. Applicant PC: "Programs for you", ask an officer. Banker PC: Program consults, record "Enrolled". Monitor: both.
4. Banker PC (as `ANL-201`): Models, train a candidate. Monitor: epochs stream in; result says "not deployed".
5. Pull the monitor's network cable or reload it: it reconnects and catches up.
