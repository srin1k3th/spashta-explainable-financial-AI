"""The Confirmed-driver gate and sensitive routing (BLUEPRINT §4.3, P7).

For every one of the 19 inputs, one on-manifold deletion: swap in the value of feature i from the 20
nearest reference-pool applicants (matched on every other feature) whose value of i differs, re-derive
FOIR, re-score; Δ = z(x) − z(x with donor value). Candidates are the top 3 non-sensitive features by Owen
value; every other feature forms the reference class. Bootstrap the 20 deltas 1,000× for a 90% interval.

Confirmed driver iff consistency (leave-one-out has the claimed sign) AND ci_lo > max(τ, P90 of the
reference class), τ = tau_frac × Σφ⁺. Fails on-manifold only → greyed. Fails both → hidden.
Sufficiency: x's values on the confirmed reasons, the reference medoids elsewhere: still a denial?
Gate cost = 19 × 20 + 20 = 400 rows.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .attribution import Attribution, Reference, column_scale, mixed_distance
from .codes import code_id
from .features import emi as emi_scalar
from .schema import load_schema

N_DONORS = 20
N_BOOT = 1000
TAU_FRAC = 0.10


@dataclass
class Gate:
    reasons: list[dict]
    sensitive_routed: list[dict]
    sufficiency: dict
    deletions: dict[str, dict]
    tau: float
    flags: list[str] = field(default_factory=list)


def _emi_vec(amount, tenure, apr):
    r = apr / 12.0
    g = (1 + r) ** tenure
    return amount * r * g / (g - 1)


def rederive_encoded(x: np.ndarray, X_new: np.ndarray) -> np.ndarray:
    """Re-derive FOIR on encoded rows, backing existing EMIs out of the original row x."""
    s = load_schema()
    i = {f: k for k, f in enumerate(s.input_names)}
    apr = s.constants["new_loan_apr"]
    existing = x[i["foir_after_loan"]] * x[i["monthly_income"]] - emi_scalar(
        x[i["loan_amount"]], x[i["loan_tenure_months"]], apr)
    X = X_new.copy()
    X[:, i["foir_after_loan"]] = (existing + _emi_vec(X[:, i["loan_amount"]], X[:, i["loan_tenure_months"]], apr)
                                  ) / X[:, i["monthly_income"]]
    return X


def donors_for(x: np.ndarray, j: int, pool: np.ndarray, scale: np.ndarray, k: int = N_DONORS) -> np.ndarray:
    """The k nearest pool rows (on every feature except j) whose value of j differs from x's."""
    cand = pool[pool[:, j] != x[j]]
    if len(cand) == 0:
        return cand
    probe = cand.copy()
    probe[:, j] = x[j]  # ignore feature j in the distance
    d = mixed_distance(x[None, :], probe, scale)[0]
    order = np.lexsort((np.arange(len(d)), d))  # stable tie-break
    return cand[order[:k]]


def _bootstrap_ci(deltas: np.ndarray, seed: int) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(deltas), size=(N_BOOT, len(deltas)))
    means = deltas[idx].mean(axis=1)
    lo, hi = np.percentile(means, [5, 95])
    return float(lo), float(hi)


def run_gate(sock, x, attribution: Attribution, ref: Reference, pool: np.ndarray, threshold: float,
             decision_id: str, tau_frac: float = TAU_FRAC, seed: int = 0) -> Gate:
    s = load_schema()
    names = s.input_names
    x = np.asarray(x, dtype=np.float64)
    a = attribution
    scale = column_scale(pool)
    z_x = a.v_full  # v(N): every medoid row equals x, so this is x's own score (no extra row)

    # one 20-row on-manifold deletion per feature, all in one batch
    batches, spans = [], {}
    for j, f in enumerate(names):
        don = donors_for(x, j, pool, scale)
        rows = np.repeat(x[None, :], len(don), axis=0)
        rows[:, j] = don[:, j]
        if f in ("monthly_income", "loan_amount", "loan_tenure_months"):
            rows = rederive_encoded(x, rows)
        spans[f] = (sum(len(b) for b in batches), len(rows))
        batches.append(rows)
    allrows = np.vstack(batches)
    z = sock.score(allrows, step="gate", decision_id=decision_id)
    deletions = {}
    for k, f in enumerate(names):
        st, n = spans[f]
        deltas = z_x - z[st:st + n]
        if n == 0:
            deletions[f] = {"delta_mean": 0.0, "ci90": [0.0, 0.0], "n_donors": 0}
            continue
        lo, hi = _bootstrap_ci(deltas, seed + k)
        deletions[f] = {"delta_mean": float(deltas.mean()), "ci90": [lo, hi], "n_donors": int(n)}

    tau = tau_frac * a.sum_positive
    ranked = sorted((f for f, v in a.owen.items() if v > 0), key=lambda f: a.owen[f], reverse=True)
    candidates = [f for f in ranked if f not in s.sensitive][:3]
    ref_class = [deletions[f]["delta_mean"] for f in names if f not in candidates]
    p90 = float(np.percentile(ref_class, 90)) if ref_class else 0.0
    bar = max(tau, p90)
    ref_mean = ref.weights @ ref.medoids / ref.weights.sum()

    def tested(f):
        d = deletions[f]
        consistency = a.loo.get(f)
        cons_ok = None if consistency is None else bool(consistency > 0)
        manifold_ok = d["ci90"][0] > bar
        return cons_ok, manifold_ok, {"consistency_ok": bool(cons_ok) if cons_ok is not None else None,
                                      "delta_mean": d["delta_mean"], "ci90": d["ci90"],
                                      "ref_class_p90": p90, "tau": tau}

    reasons = []
    for f in candidates:
        cons_ok, man_ok, test = tested(f)
        if cons_ok and man_ok:
            status = "confirmed"
        elif not cons_ok and not man_ok:
            continue  # fails both: hidden
        else:
            status = "greyed"
        j = names.index(f)
        feat = s.feature(f)
        if feat["type"] == "categorical":
            direction = "is"
        else:
            direction = "up" if x[j] >= ref_mean[j] else "down"
        phi = a.owen[f]
        share = phi / a.sum_positive if a.sum_positive > 0 else 0.0
        reasons.append({"rank": len(reasons) + 1, "feature": f, "group": s.group_of[f], "direction": "toward_denial",
                        "code_id": code_id(f, x[j], direction), "phi": phi, "share_exact": share,
                        "share_rounded": round(min(1.0, max(0.0, round(share * 10) / 10)), 1),
                        "status": status, "test": test})

    sensitive_routed = []
    for f in s.sensitive:
        cons_ok, man_ok, test = tested(f)
        confirmed = man_ok and cons_ok is not False
        if f in a.owen and a.owen[f] <= 0 and not confirmed:
            continue
        sensitive_routed.append({"feature": f, "phi": a.owen.get(f), "status": "confirmed" if confirmed else "not_confirmed",
                                 "flag_for_review": bool(confirmed), "test": test})

    # sufficiency: x on the confirmed reasons, reference medoids elsewhere
    mask = np.zeros(len(names), bool)
    for r in reasons:
        if r["status"] == "confirmed":
            mask[names.index(r["feature"])] = True
    rows = ref.medoids.copy()
    rows[:, mask] = x[mask]
    zs = sock.score(rows, step="gate", decision_id=decision_id)
    still = float(zs @ ref.weights / ref.weights.sum()) >= threshold
    flags = [] if still else ["many_small_factors"]
    return Gate(reasons=reasons, sensitive_routed=sensitive_routed, sufficiency={"still_denied": bool(still)},
                deletions=deletions, tau=tau, flags=flags)
