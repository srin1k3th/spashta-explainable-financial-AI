"""Independent offline benchmark. No applicant mapping or demo-model export.

I. Yeh, Default of Credit Card Clients (UCI, CC BY 4.0), doi:10.24432/C55S3H.
Install xlrd, save the unmodified archive to loans/data/out/uci350.zip:
https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip
Run python -m loans.data.benchmark. Keep only aggregate metrics.
"""
import io
import json
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from loans.core.adapter import CallableAdapter, file_sha256
from loans.core.counted import CountedSocket, sigmoid

SOURCE = Path(__file__).with_name("out") / "uci350.zip"
DIGEST = "56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602"
INPUTS = ["LIMIT_BAL", "PAY_0", *[f"PAY_{i}" for i in range(2, 7)],
          *[f"{prefix}{i}" for prefix in ("BILL_AMT", "PAY_AMT") for i in range(1, 7)]]
TARGET = "default payment next month"


def select(frame):
    x, y = frame[INPUTS], frame[TARGET]
    if not np.isfinite(x).all().all() or set(y) != {0, 1}:
        raise ValueError("Invalid credit history or outcome")
    return x, y


def read(source):
    if file_sha256(source) != DIGEST:
        raise ValueError("Unexpected UCI archive digest")
    with zipfile.ZipFile(source) as archive:
        data = archive.read("default of credit card clients.xls")
    frame = pd.read_excel(io.BytesIO(data), header=1, usecols=INPUTS + [TARGET])
    if len(frame) != 30000:
        raise ValueError("Unexpected record count")
    return select(frame)


def metrics(y, p):
    return dict(auc=roc_auc_score(y, p), ap=average_precision_score(y, p),
                brier=brier_score_loss(y, p))


def run():
    start = time.perf_counter()
    x, y = read(SOURCE)
    # Keep identical feature vectors together even when outcomes differ.
    groups = pd.util.hash_pandas_object(x, index=False)
    split = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    train, test = next(split.split(x, y, groups))
    assert set(groups.iloc[train]).isdisjoint(groups.iloc[test])
    x, y = x.to_numpy(dtype=float), y.to_numpy()
    model = make_pipeline(StandardScaler(), MLPClassifier(
        hidden_layer_sizes=(16,), random_state=42, max_iter=100, early_stopping=True))
    with threadpool_limits(limits=1):
        model.fit(x[train], y[train])
        socket = CountedSocket(CallableAdapter(lambda a: model.predict_proba(a)[:, 1],
                                               "uci350-mlp16-seed42"))
        pred = sigmoid(socket.score(x[test], decision_id="uci350"))
    return dict(train=len(train), test=len(test), defaults=int(y[test].sum()),
                baseline=metrics(y[test], np.full(len(test), y[train].mean())),
                mlp=metrics(y[test], pred), calls=socket.log, seconds=time.perf_counter()-start)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
