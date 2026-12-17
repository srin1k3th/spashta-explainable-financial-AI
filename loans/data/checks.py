"""H3 read-only preflight on the exported M1, with counted calls."""
from copy import deepcopy
import json
from pathlib import Path
import time

import numpy as np
from sklearn.metrics import roc_auc_score

from loans.core.adapter import load_m1
from loans.core.attribution import build_reference
from loans.core.counted import CountedSocket
from loans.core.features import encode, to_model_row
from loans.core.gate import rederive_encoded
from loans.core.schema import load_schema
from .api import load_split


def persona(name):
    path = Path(__file__).with_name("personas") / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def corrected(meena):
    a = deepcopy(meena)
    gold = next(t for t in a["bureau"]["tradelines"] if t["kind"] == "gold_loan")
    gold.update(dpd_bucket_12m=0, late_month=None)
    return a


def leave_one_out(sock, x, score, ref):
    names = load_schema().input_names
    batches = []
    for j, name in enumerate(names):
        rows = np.tile(x, (len(ref.medoids), 1))
        rows[:, j] = ref.medoids[:, j]
        if name in {"monthly_income", "loan_amount", "loan_tenure_months"}:
            rows = rederive_encoded(x, rows)
        batches.append(rows)
    z = sock.score(np.vstack(batches), "gate", "loo").reshape(len(names), -1)
    drops = score - np.average(z, axis=1, weights=ref.weights)
    return dict(zip(names, drops.tolist()))


def check():
    start = time.perf_counter()
    adapter, meta = load_m1()
    sock = CountedSocket(adapter)
    threshold = meta["threshold_logodds"]
    test = load_split("test")
    scores = sock.score(encode(test), decision_id="test")
    pool = encode(load_split("refpool"))
    ref = build_reference(pool, sock.score(pool, decision_id="refpool"), threshold)
    a = persona("meena")
    x = encode([to_model_row(p) for p in (a, corrected(a), persona("farida"))])
    z = sock.score(x, "replay", "personas")
    drops = leave_one_out(sock, x[0], z[0], ref)
    return dict(hash_ok=adapter.version_hash == meta["sha256"], parity=meta["max_probability_error"],
                approval_calib=meta["approval_rate_calib"], auc=roc_auc_score(test.default, scores),
                approval_test=float((scores < threshold).mean()), top=max(drops, key=drops.get),
                meena=float(z[0]-threshold), corrected=float(z[1]-threshold), farida=float(z[2]-threshold),
                drops=drops, batches=sock.log, seconds=time.perf_counter()-start)


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
