"""Stub models and a synthetic reference pool for L-core tests (until L-data's M1 lands)."""
import numpy as np

from loans.core.adapter import CallableAdapter
from loans.core.counted import sigmoid
from loans.core.schema import load_schema


def random_rows(n, seed=0):
    """Encoded rows (n, 19) inside the schema ranges."""
    s = load_schema()
    rng = np.random.default_rng(seed)
    X = np.empty((n, 19))
    for j, f in enumerate(s.features):
        if f.get("levels"):
            X[:, j] = rng.integers(0, len(f["levels"]), n)
        else:
            lo, hi = f["min"], f["max"]
            X[:, j] = rng.uniform(lo, min(hi, lo + (hi - lo) * 0.5), n)
    return X


def scales():
    s = load_schema()
    out = np.ones(19)
    for j, f in enumerate(s.features):
        if not f.get("levels"):
            out[j] = (min(f["max"], f["min"] + (f["max"] - f["min"]) * 0.5) - f["min"]) or 1.0
    return out


def linear_stub(seed=3):
    """Additive model in log-odds: z = b + sum_j w_j * x_j / scale_j (exact Shapley known in closed form)."""
    rng = np.random.default_rng(seed)
    w = rng.normal(0, 1, 19)
    sc = scales()
    b = -0.5

    def fn(X):
        return sigmoid(b + (X / sc) @ w)

    return CallableAdapter(fn, version_hash=f"linear-stub-{seed}"), w, sc, b


def interaction_stub(seed=4):
    """Non-additive model (interactions inside and across groups)."""
    lin, w, sc, b = linear_stub(seed)

    def fn(X):
        Z = X / sc
        z = b + Z @ w + 1.5 * Z[:, 1] * Z[:, 15] - 0.8 * Z[:, 0] * Z[:, 3] + 0.6 * np.tanh(Z[:, 9] - Z[:, 13])
        return sigmoid(z)

    return CallableAdapter(fn, version_hash=f"interaction-stub-{seed}")
