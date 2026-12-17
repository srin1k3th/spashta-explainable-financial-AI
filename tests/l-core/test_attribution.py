"""Pass checks for L-core Task 3: reference, exact group Shapley, Owen values (P6)."""
import numpy as np
import pytest

from helpers import interaction_stub, linear_stub, random_rows
from loans.core.attribution import attribute, build_reference
from loans.core.counted import CountedSocket
from loans.core.schema import load_schema


@pytest.fixture(scope="module")
def setup():
    adapter, w, sc, b = linear_stub()
    sock = CountedSocket(adapter)
    pool = random_rows(5000, seed=11)
    z = sock.score(pool, step="other", decision_id="setup")
    threshold = float(np.quantile(z, 0.55))  # ~55% approved (score below threshold)
    ref = build_reference(pool, z, threshold, n_medoids=20, seed=7)
    return adapter, w, sc, b, sock, pool, z, threshold, ref


def test_reference_is_20_medoids_from_near_cutoff_approvals(setup):
    *_, pool, z, threshold, ref = setup
    approved = z < threshold
    assert ref.medoids.shape == (20, 19)
    assert abs(ref.pool_size - round(0.10 * approved.sum())) <= 1
    assert ref.weights.sum() == pytest.approx(ref.pool_size)
    # every medoid is an approved applicant near the cut-off
    zm = np.array([z[np.where((pool == m).all(axis=1))[0][0]] for m in ref.medoids])
    assert (zm < threshold).all()
    assert zm.min() >= np.sort(z[approved])[-ref.pool_size] - 1e-12


def test_linear_model_group_shapley_is_closed_form(setup):
    adapter, w, sc, b, sock, pool, z, threshold, ref = setup
    s = load_schema()
    x = random_rows(1, seed=99)[0]
    a = attribute(sock, x, ref, decision_id="LIN")
    contrib = w * (x - ref.weights @ ref.medoids / ref.weights.sum()) / sc
    for g, feats in s.groups.items():
        idx = [s.input_names.index(f) for f in feats]
        assert a.group_values[g] == pytest.approx(contrib[idx].sum(), abs=1e-9)
    for f, phi in a.owen.items():
        assert phi == pytest.approx(contrib[s.input_names.index(f)], abs=1e-9)


@pytest.mark.parametrize("seed", [5, 6, 7])
def test_efficiency_and_owen_sums_on_a_nonadditive_model(setup, seed):
    *_, ref = setup
    sock = CountedSocket(interaction_stub())
    x = random_rows(1, seed=seed)[0]
    a = attribute(sock, x, ref, decision_id=f"NL{seed}")
    assert sum(a.group_values.values()) == pytest.approx(a.v_full - a.v_empty, abs=1e-9)
    s = load_schema()
    assert len(a.top_groups) == 2
    for g in a.top_groups:
        assert sum(a.owen[f] for f in s.groups[g]) == pytest.approx(a.group_values[g], abs=1e-9)
    assert a.sum_positive == pytest.approx(sum(v for v in a.group_values.values() if v > 0))


def test_row_budget(setup):
    *_, ref = setup
    sock = CountedSocket(interaction_stub())
    x = random_rows(1, seed=21)[0]
    a = attribute(sock, x, ref, decision_id="R")
    s = load_schema()
    owen_max = sum(16 * (2 ** len(s.groups[g]) - 2) * 20 for g in a.top_groups)
    rows = sock.rows("R")
    assert rows["level1"] <= 2 * 640
    assert rows["owen"] <= owen_max
    assert rows["level1"] + rows["owen"] <= 15360
    assert a.rows == rows


def test_rerun_on_second_draw_reports_agreement(setup):
    *_, sock, pool, z, threshold, ref = setup
    ref2 = build_reference(pool, z, threshold, n_medoids=20, seed=8)
    a = attribute(sock, random_rows(1, seed=5)[0], ref, decision_id="RR", rerun_reference=ref2)
    assert a.rerun_top_group is not None
    assert isinstance(a.rerun_agrees, bool)


def test_shares(setup):
    *_, sock, pool, z, threshold, ref = setup
    a = attribute(sock, random_rows(1, seed=5)[0], ref, decision_id="SH")
    for f, sh in a.shares.items():
        assert sh == pytest.approx(a.owen[f] / a.sum_positive)
