"""Pass checks for L-core Task 4: the Confirmed-driver gate (P7)."""
import numpy as np
import pytest

from helpers import interaction_stub, linear_stub, random_rows
from loans.core.adapter import CallableAdapter
from loans.core.attribution import attribute, build_reference
from loans.core.counted import CountedSocket, sigmoid
from loans.core.gate import run_gate
from loans.core.schema import load_schema

S = load_schema()
IDX = {f: i for i, f in enumerate(S.input_names)}


def _setup(adapter, seed=11):
    sock = CountedSocket(adapter)
    pool = random_rows(5000, seed=seed)
    z = sock.score(pool, decision_id="setup")
    thr = float(np.quantile(z, 0.55))
    return sock, pool, thr, build_reference(pool, z, thr, seed=7)


def _denied(sock, pool, thr, k=5):
    z = sock.score(pool[:500], decision_id="setup")
    return [pool[i] for i in np.where(z >= thr)[0][:k]]


def test_gate_costs_400_rows_without_cache():
    adapter = interaction_stub()
    sock, pool, thr, ref = _setup(adapter)
    x = _denied(sock, pool, thr, 1)[0]
    fresh = CountedSocket(adapter, cache=False)
    a = attribute(fresh, x, ref, "G")
    g = run_gate(fresh, x, a, ref, pool, thr, "G")
    assert fresh.rows("G")["gate"] == 400
    assert len(g.deletions) == 19


def test_no_sensitive_reason_and_shapes():
    sock, pool, thr, ref = _setup(interaction_stub())
    for i, x in enumerate(_denied(sock, pool, thr, 5)):
        a = attribute(sock, x, ref, f"D{i}")
        g = run_gate(sock, x, a, ref, pool, thr, f"D{i}")
        assert len(g.reasons) <= 3
        for r in g.reasons:
            assert r["feature"] not in S.sensitive
            assert r["status"] in ("confirmed", "greyed")
            lo, hi = r["test"]["ci90"]
            assert lo <= r["test"]["delta_mean"] <= hi
        for x_ in g.sensitive_routed:
            assert x_["feature"] in S.sensitive


def test_strong_driver_confirmed_and_inert_feature_not():
    """A model that leans hard on max_dpd_12m and ignores card utilisation."""
    w_dpd = 1.2

    def fn(X):
        return sigmoid(-1.0 + w_dpd * X[:, IDX["max_dpd_12m"]] + 0.000002 * X[:, IDX["loan_amount"]]
                       - 0.00002 * X[:, IDX["monthly_income"]])

    adapter = CallableAdapter(fn, "dpd-stub")
    sock, pool, thr, ref = _setup(adapter)
    x = pool[0].copy()
    x[IDX["max_dpd_12m"]] = 3
    x[IDX["card_utilisation_pct"]] = 90
    a = attribute(sock, x, ref, "M")
    g = run_gate(sock, x, a, ref, pool, thr, "M")
    by = {r["feature"]: r for r in g.reasons}
    assert by["max_dpd_12m"]["status"] == "confirmed"
    assert "card_utilisation_pct" not in by or by["card_utilisation_pct"]["status"] != "confirmed"
    assert g.deletions["card_utilisation_pct"]["delta_mean"] == pytest.approx(0.0, abs=1e-9)


def test_deterministic():
    sock, pool, thr, ref = _setup(linear_stub()[0])
    x = _denied(sock, pool, thr, 1)[0]
    a = attribute(sock, x, ref, "X")
    g1 = run_gate(sock, x, a, ref, pool, thr, "X")
    g2 = run_gate(sock, x, a, ref, pool, thr, "X")
    assert g1.reasons == g2.reasons
