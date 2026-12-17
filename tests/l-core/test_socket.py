"""Pass checks for L-core Task 2: adapters and the counted socket (P5)."""
import numpy as np
import pytest
from fastapi.testclient import TestClient

from loans.core.adapter import CallableAdapter, HttpAdapter, JoblibAdapter, OnnxAdapter, load_m1
from loans.core.http_server import make_app
from loans.core.counted import CountedSocket, logit


@pytest.fixture(scope="module")
def stub_model(tmp_path_factory):
    """A small sklearn pipeline on 19 columns, saved as ONNX and joblib (stands in for M1)."""
    import joblib
    from skl2onnx import to_onnx
    from sklearn.compose import ColumnTransformer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler

    rng = np.random.default_rng(0)
    X = rng.random((2000, 19))
    X[:, 5] = rng.integers(0, 5, 2000)
    y = (X[:, 1] + 0.3 * (X[:, 5] == 2) + rng.normal(0, 0.2, 2000) > 0.7).astype(int)
    ct = ColumnTransformer([("oh", OneHotEncoder(categories=[list(range(5))], handle_unknown="ignore"), [5])],
                           remainder=StandardScaler())
    m = make_pipeline(ct, LogisticRegression(max_iter=500)).fit(X, y)
    d = tmp_path_factory.mktemp("models")
    onx = to_onnx(m, X[:1].astype(np.float32), options={"zipmap": False})
    (d / "m.onnx").write_bytes(onx.SerializeToString())
    joblib.dump(m, d / "m.joblib")
    return d, m


def _rows(n, seed=1):
    rng = np.random.default_rng(seed)
    X = rng.random((n, 19))
    X[:, 5] = rng.integers(0, 5, n)
    return X


def test_onnx_joblib_agree(stub_model):
    d, m = stub_model
    X = _rows(1000)
    p_onnx = OnnxAdapter(d / "m.onnx").predict_proba(X)
    p_job = JoblibAdapter(d / "m.joblib").predict_proba(X)
    assert np.abs(p_onnx - p_job).max() < 1e-5


def test_onnx_and_http_identical_and_12000_rows_is_3_posts(stub_model):
    d, _ = stub_model
    onnx = OnnxAdapter(d / "m.onnx")
    client = TestClient(make_app(onnx))
    http = HttpAdapter("http://testserver", client=client)
    assert http.version_hash == onnx.version_hash
    X = _rows(1000)
    assert np.array_equal(onnx.predict_proba(X), http.predict_proba(X))
    http.posts = 0
    http.predict_proba(_rows(12000, seed=2))
    assert http.posts == 3


def test_counts_exact_and_cache_costs_zero(stub_model):
    d, _ = stub_model
    sock = CountedSocket(OnnxAdapter(d / "m.onnx"))
    X = _rows(640)
    a = sock.score(X, step="level1", decision_id="D1")
    assert sock.rows("D1") == {"level1": 640}
    b = sock.score(X, step="level1", decision_id="D1")  # identical rows: cached
    assert np.array_equal(a, b)
    assert sock.rows("D1") == {"level1": 640}
    sock.score(np.vstack([X[:10], _rows(5, seed=9)]), step="gate", decision_id="D1")
    assert sock.rows("D1") == {"level1": 640, "gate": 5}
    assert sock.rows("D2") == {}
    assert len(sock.log) == 3
    # log-odds, not probabilities
    p = OnnxAdapter(d / "m.onnx").predict_proba(X)
    assert np.allclose(a, logit(p))


def test_duplicate_rows_inside_one_batch_count_once(stub_model):
    d, _ = stub_model
    sock = CountedSocket(OnnxAdapter(d / "m.onnx"))
    X = _rows(3)
    sock.score(np.vstack([X, X, X]), step="owen", decision_id="D1")
    assert sock.rows("D1") == {"owen": 3}


def test_callable_adapter_adds_in_log_odds(stub_model):
    d, _ = stub_model
    base = OnnxAdapter(d / "m.onnx")
    m3 = CallableAdapter(lambda X: 1 / (1 + np.exp(-(logit(base.predict_proba(X)) + 0.9 * (X[:, 5] == 2)))),
                         version_hash=base.version_hash + "+home0.9")
    X = _rows(200)
    diff = logit(m3.predict_proba(X)) - logit(base.predict_proba(X))
    assert np.allclose(diff[X[:, 5] == 2], 0.9, atol=1e-4)
    assert np.allclose(diff[X[:, 5] != 2], 0.0, atol=1e-6)


def test_load_m1_prefers_onnx(stub_model, tmp_path):
    d, _ = stub_model
    (tmp_path / "m1.onnx").write_bytes((d / "m.onnx").read_bytes())
    (tmp_path / "m1_meta.json").write_text('{"threshold_prob": 0.5, "threshold_logodds": 0.0}', encoding="utf-8")
    adapter, meta = load_m1(tmp_path)
    assert isinstance(adapter, OnnxAdapter)
    assert meta["threshold_logodds"] == 0.0
