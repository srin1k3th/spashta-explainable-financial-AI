"""Worker process for the live training demo. Runs outside the server process (no GIL contention, the
event loop never waits on it) and reports genuine per-epoch numbers through a multiprocessing queue.

It trains a *candidate* with M1's exact pipeline and settings (loans/data/train.py: one-hot + scaling,
MLP 12 tanh units, alpha 1, seed 42), one epoch at a time with partial_fit so progress is real. The
candidate is evaluated and then discarded: decisions always use the M1 file on disk, checked against its
manifest hash. Nothing here can change a decision.
"""
from __future__ import annotations

import time
import warnings


def run(q, epochs: int):
    try:
        import numpy as np
        from sklearn.exceptions import ConvergenceWarning
        from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
        from threadpoolctl import threadpool_limits

        from loans.core.adapter import load_m1
        from loans.core.features import encode
        from loans.data.api import load_split
        from loans.data.train import pipeline

        t0 = time.perf_counter()
        q.put(dict(phase="loading"))
        train, calib, test = load_split("train"), load_split("calib"), load_split("test")
        Xtr, Xca, Xte = encode(train), encode(calib), encode(test)
        ytr, yca, yte = (d["default"].to_numpy() for d in (train, calib, test))
        pipe = pipeline()
        prep, net = pipe.steps[0][1], pipe.steps[1][1]
        with threadpool_limits(limits=1):
            Ztr = prep.fit_transform(Xtr)
            Zca, Zte = prep.transform(Xca), prep.transform(Xte)
        q.put(dict(phase="training", epoch=0, epochs=epochs, n_train=int(len(ytr)), n_val=int(len(yca)),
                   features_in=int(Xtr.shape[1]), inputs_after_encoding=int(Ztr.shape[1]),
                   architecture=f"MLP {net.hidden_layer_sizes} {net.activation}, alpha {net.alpha}, seed {net.random_state}",
                   seconds=round(time.perf_counter() - t0, 2)))
        rng = np.random.default_rng(42)
        warnings.simplefilter("ignore", ConvergenceWarning)
        t1 = time.perf_counter()
        for e in range(1, epochs + 1):
            order = rng.permutation(len(ytr))
            with threadpool_limits(limits=1):
                net.partial_fit(Ztr[order], ytr[order], classes=np.array([0, 1]))
                pv = net.predict_proba(Zca)[:, 1]
            el = time.perf_counter() - t1
            q.put(dict(phase="training", epoch=e, epochs=epochs, train_loss=float(net.loss_),
                       val_loss=float(log_loss(yca, pv)), val_auc=float(roc_auc_score(yca, pv)),
                       val_brier=float(brier_score_loss(yca, pv)), seconds=round(el, 2),
                       eta_seconds=round(el / e * (epochs - e), 1)))
        pc = net.predict_proba(Zte)[:, 1]
        adapter, meta = load_m1()
        pm = adapter.predict_proba(Xte)  # the live M1 on the same held-out rows
        q.put(dict(phase="done", epochs=epochs, seconds=round(time.perf_counter() - t0, 2), n_test=int(len(yte)),
                   candidate=dict(auc=float(roc_auc_score(yte, pc)), brier=float(brier_score_loss(yte, pc))),
                   live_m1=dict(auc=float(roc_auc_score(yte, pm)), brier=float(brier_score_loss(yte, pm)),
                                sha256=meta["sha256"][:12]),
                   deployed=False))
    except Exception as ex:  # report, never crash the server
        q.put(dict(phase="failed", error=f"{type(ex).__name__}: {ex}"))
