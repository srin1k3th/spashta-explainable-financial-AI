"""Explicit offline Bank X build. Never called from the app."""
import json
import time

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from skl2onnx import to_onnx
from threadpoolctl import threadpool_limits

from loans.core.adapter import CallableAdapter, OnnxAdapter
from loans.core.counted import CountedSocket, sigmoid
from loans.core.features import encode
from loans.core.schema import load_schema
from .api import OUT, load_split


def pipeline():
    fields = load_schema().features
    cat = [i for i, f in enumerate(fields) if f["type"] == "categorical"]
    categories = [list(range(len(fields[i]["levels"]))) for i in cat]
    encoder = OneHotEncoder(categories=categories, sparse_output=False, handle_unknown="ignore")
    inputs = ColumnTransformer([("categories", encoder, cat)], remainder=StandardScaler())
    net = MLPClassifier(hidden_layer_sizes=(12,), activation="tanh", alpha=1.,
                        random_state=42, max_iter=200, tol=.0002, n_iter_no_change=8)
    return make_pipeline(inputs, net)


def train():
    start = time.perf_counter()
    data = load_split("train")
    x = encode(data)
    with threadpool_limits(limits=1):
        model = pipeline().fit(x, data["default"].to_numpy())
    graph = to_onnx(model, x[:1].astype(np.float32), options={"zipmap": False},
                    target_opset=18, name="Bank_X_M1")
    path = OUT / "m1.onnx"
    candidate = OUT / "m1.candidate.onnx"
    candidate.write_bytes(graph.SerializeToString())
    calib = encode(load_split("calib")).astype(np.float32)
    exported = CountedSocket(OnnxAdapter(candidate))
    native = CountedSocket(CallableAdapter(lambda rows: model.predict_proba(rows)[:, 1], "sklearn"))
    scores = exported.score(calib, decision_id="calib")
    expected = native.score(calib, decision_id="parity")
    diff = float(np.max(np.abs(sigmoid(scores)-sigmoid(expected))))
    if diff >= 1e-5:
        raise ValueError(f"ONNX calibration mismatch {diff}")
    threshold = float(np.quantile(scores, .55))
    meta = dict(name="M1", label="Bank X", seed=42, sha256=exported.version_hash,
                threshold_logodds=threshold, threshold_prob=float(sigmoid(threshold)),
                approval_rate_calib=float((scores < threshold).mean()),
                max_probability_error=diff, n_train=len(x), n_calib=len(calib),
                iterations=model[-1].n_iter_)
    candidate.replace(path)
    (OUT / "m1_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(meta, exported.log, native.log, f"Elapsed {time.perf_counter()-start:.2f}s")
    return meta


if __name__ == "__main__":
    train()
